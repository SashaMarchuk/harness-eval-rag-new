"""Cache replay, preview and pruning through the offline CLI."""

import json
from contextlib import closing

import duckdb
import pytest
import yaml
from test_enrich_cli import FIXTURES, REPLIES, calls, change_model, setup_project
from test_enrich_publication import read_notes

from mnv import enrich_cache
from mnv.cli import main
from mnv.config import load_config
from mnv.embeddings import HashEmbedder
from mnv.enrich import (
    MEETING_SCHEMA,
    SEGMENT_SCHEMA,
    meeting_prompt,
    meeting_source,
    segment_prompt,
    segment_source,
)
from mnv.enrich_store import read_meetings
from mnv.providers import ProviderError
from mnv.windows import token_count

TRANSCRIPT = (FIXTURES / "meeting.txt").read_text()


def cache_entries(tmp_path):
    return sorted((tmp_path / ".mnv" / "enrich-cache").glob("*.json"))


def test_replay_skips_provider_embedding_and_store_write(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": TRANSCRIPT},
                          [REPLIES["mixed"], REPLIES["meeting"]])
    config_file = tmp_path / "mnv.yaml"
    config = yaml.safe_load(config_file.read_text())
    config["models"]["summarize"]["argv"].append("{schema_file}")
    config_file.write_text(yaml.safe_dump(config))
    assert main(["enrich"]) == 0
    assert "3 items dropped" in capsys.readouterr().out
    entries = cache_entries(tmp_path)
    assert len(entries) == 2
    before = {p: p.read_bytes() for p in entries}
    segment = next(json.loads(data)["reply"] for data in before.values()
                   if "items" in json.loads(data)["reply"])
    assert segment["items"] == REPLIES["mixed"]["items"][:3]
    old_store = store.read_bytes()
    inode = store.stat().st_ino

    def fail(*_args):
        pytest.fail("unchanged enrichment must not embed")

    monkeypatch.setattr(HashEmbedder, "embed", fail)
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 2
    assert capsys.readouterr().err == ""
    assert store.read_bytes() == old_store and store.stat().st_ino == inode
    assert {p: p.read_bytes() for p in cache_entries(tmp_path)} == before


@pytest.mark.parametrize("change", ["prompt", "schema", "model", "date", "input"])
def test_invalidates_changed_input(tmp_path, monkeypatch, capsys, offline_network, change):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": TRANSCRIPT},
                          [REPLIES["segment"], REPLIES["meeting"]] * 2)
    assert main(["enrich"]) == 0
    capsys.readouterr()
    if change == "prompt":
        monkeypatch.setattr(enrich_cache, "PROMPT_VERSION", 2)
    elif change == "schema":
        monkeypatch.setattr(enrich_cache, "SCHEMA_VERSION", enrich_cache.SCHEMA_VERSION + 1)
    elif change == "model":
        change_model(tmp_path)
    else:
        updated = (TRANSCRIPT.replace("2026-11-03", "2026-11-04") if change == "date"
                   else TRANSCRIPT.replace("on Friday", "on Monday"))
        (tmp_path / "meetings" / "eng" / "a.txt").write_text(updated)
        assert main(["sync"]) == 0
        assert main(["build"]) == 0
        assert capsys.readouterr().err == ""
    assert main(["enrich"]) == 0
    expected = 3 if change == "input" else 4
    assert len(calls(tmp_path)) == expected
    assert len(cache_entries(tmp_path)) == expected
    if change == "input":
        assert "Write a segment title" in calls(tmp_path)[-1]
        assert main(["enrich", "--prune"]) == 0
        assert len(cache_entries(tmp_path)) == 2
        assert main(["enrich"]) == 0
        assert len(calls(tmp_path)) == expected
    assert read_notes(store)[1] == [("a", REPLIES["meeting"]["summary"])]
    if change == "date":
        assert "Meeting date: 2026-11-04" in calls(tmp_path)[2]


def test_partial_segment_reuse_and_invalid_reply_exclusion(tmp_path, monkeypatch, capsys, offline_network):
    notes = REPLIES["topics"]
    bad = {"title": " ".join(["long"] * 20), "summary": "Invalid", "items": []}
    store = setup_project(tmp_path, monkeypatch, capsys,
                          {"a.txt": (FIXTURES.parent / "topics.txt").read_text()},
                          [notes[0], bad, bad, *notes[1:]])
    before = store.read_bytes()
    assert main(["enrich"]) == 1
    assert "a#s02" in capsys.readouterr().err
    assert store.read_bytes() == before
    assert len(cache_entries(tmp_path)) == 1
    assert json.loads(cache_entries(tmp_path)[0].read_text())["reply"] == notes[0]
    assert main(["enrich"]) == 0
    assert capsys.readouterr().err == ""
    assert len(calls(tmp_path)) == 6
    assert read_notes(store)[1] == [("a", notes[3]["summary"])]
    assert len(cache_entries(tmp_path)) == 4


def test_validated_replies_survive_publication_failure(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": TRANSCRIPT},
                          [REPLIES["segment"], REPLIES["meeting"]])
    original = store.read_bytes()
    with monkeypatch.context() as patch:
        def fail(*_args):
            raise ProviderError("embedding failed")

        patch.setattr(HashEmbedder, "embed", fail)
        assert main(["enrich"]) == 1
        assert "embedding failed" in capsys.readouterr().err
        assert store.read_bytes() == original
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 2
    assert read_notes(store)[1] == [("a", REPLIES["meeting"]["summary"])]


@pytest.mark.parametrize("corrupt", [{"title": 3}, {"items": [{"type": "quote"}]}])
def test_invalid_cached_reply_is_replaced(tmp_path, monkeypatch, capsys, offline_network, corrupt):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": TRANSCRIPT},
                          [REPLIES["segment"], REPLIES["meeting"], REPLIES["mixed"]])
    assert main(["enrich"]) == 0
    for path in cache_entries(tmp_path):
        entry = json.loads(path.read_text())
        if "title" in entry["reply"]:
            entry["reply"].update(corrupt)
            path.write_text(json.dumps(entry))
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 3
    assert "3 items dropped" in capsys.readouterr().out
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        assert conn.execute("SELECT count(*) FROM items").fetchone() == (3,)


@pytest.mark.parametrize("legacy", [False, True], ids=["current-key", "legacy-key"])
@pytest.mark.parametrize(("field", "value", "valid"), [
    ("title", "Liefertermin", False),
    ("title", "Lieferstatus", False),
    ("summary", "Lieferstatus", False),
    ("title", "Liefertermin November", False),
    ("title", "Releasetermin November", False),
    ("title", "Lieferstatus November", False),
    ("summary", "Lieferstatus November", False),
    ("title", "Projektplan in Arbeit", False),
    ("summary", "Projektplan in Arbeit", False),
    ("title", "Projektplan in Papierform", False),
    ("summary", "Projektplan in Papierform", False),
    ("title", "Projektplan", False),
    ("summary", "Projektplan", False),
    ("title", "Entregables", False),
    ("title", "Date de publication", False),
    ("summary", "Date de publication", False),
    ("summary", "Nous allons publier la nouvelle version du logiciel vendredi matin avec toute notre équipe.", False),
    ("title", "Status", True),
])
def test_segment_language_cache_replay(tmp_path, monkeypatch, capsys, offline_network, legacy,
                                       field, value, valid):
    good = {**REPLIES["segment"], "title": "Status"}
    transcript = TRANSCRIPT
    if value in {
        "Releasetermin November", "Lieferstatus November", "Projektplan in Arbeit", "Projektplan in Papierform",
    }:
        transcript = transcript.replace("The launch is ready.", f"The German slide says {value}.")
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": transcript},
                          [good, REPLIES["meeting"], good])
    assert main(["enrich"]) == 0
    original_calls = calls(tmp_path)
    assert len(original_calls) == 2
    meeting, = read_meetings(store)
    segment, = meeting.segments
    prompt = segment_prompt(meeting, segment)
    config = load_config(tmp_path / "mnv.yaml")
    cache = enrich_cache.EnrichCache(config.data_dir / "enrich-cache", config.models["summarize"])
    key = cache.key(enrich_cache.digest(prompt), prompt, SEGMENT_SCHEMA)
    current_path = cache.directory / f"{key.key}.json"
    if legacy:
        current_path.unlink()
        key = cache.key(segment_source(meeting, segment, legacy=True), prompt, SEGMENT_SCHEMA)
    cache.write(key, {**good, field: value})

    expected_notes = ([(segment.segment_id, good["title"], good["summary"])],
                      [("a", REPLIES["meeting"]["summary"])])
    expected_calls = original_calls if valid else [*original_calls, original_calls[0]]
    for _ in range(2):  # First validate the seed, then replay the validated entry.
        assert main(["enrich"]) == 0
        assert calls(tmp_path) == expected_calls
        assert read_notes(store) == expected_notes
        assert json.loads(current_path.read_text())["reply"] == good


def cache_snapshot(tmp_path):
    return {path.name: path.read_bytes() for path in cache_entries(tmp_path)}


def test_dry_run_without_cache(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys,
                          {"a.txt": TRANSCRIPT, "b.txt": "Omar: Finish the manual.\n"}, [])
    meetings = read_meetings(store)
    expected = sum(token_count(segment_prompt(meeting, segment)["content"]) + 92
                   for meeting in meetings for segment in meeting.segments)
    before = store.read_bytes()
    assert not (tmp_path / ".mnv" / "enrich-cache").exists()
    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == f"Planned 4 calls, {expected} input tokens\n"
    assert calls(tmp_path) == []
    assert store.read_bytes() == before
    assert not (tmp_path / ".mnv" / "enrich-cache").exists()


def test_dry_run_mixed_cache_and_uncached_summary(tmp_path, monkeypatch, capsys, offline_network):
    notes = REPLIES["topics"]
    bad = {"title": " ".join(["word"] * 20), "summary": "Invalid", "items": []}
    store = setup_project(tmp_path, monkeypatch, capsys,
                          {"a.txt": (FIXTURES.parent / "topics.txt").read_text()},
                          [notes[0], bad, bad, *notes[1:]])
    assert main(["enrich"]) == 1
    capsys.readouterr()
    meeting = read_meetings(store)[0]
    expected = (sum(token_count(segment_prompt(meeting, s)["content"])
                    for s in meeting.segments[1:]) + 92 * len(meeting.segments))
    before, cache_before, calls_before = store.read_bytes(), cache_snapshot(tmp_path), calls(tmp_path)
    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == f"Planned 3 calls, {expected} input tokens\n"
    assert calls(tmp_path) == calls_before
    assert cache_snapshot(tmp_path) == cache_before
    assert store.read_bytes() == before
    assert main(["enrich"]) == 0
    capsys.readouterr()
    assert len(calls(tmp_path)) == len(calls_before) + 3
    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == "Planned 0 calls, 0 input tokens\n"


def test_changed_segment_reuses_unchanged_inputs(tmp_path, monkeypatch, capsys, offline_network):
    notes = REPLIES["topics"]
    text = (FIXTURES.parent / "topics.txt").read_text()
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": text}, [*notes, notes[0], notes[3]])
    assert main(["enrich"]) == 0
    capsys.readouterr()
    (tmp_path / "meetings" / "eng" / "a.txt").write_text(text.replace("tomato", "pepper", 1))
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    capsys.readouterr()
    meeting = read_meetings(store)[0]
    expected = token_count(segment_prompt(meeting, meeting.segments[0])["content"]) + 92 * 3
    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == f"Planned 2 calls, {expected} input tokens\n"
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 5
    assert "Write a segment title" in calls(tmp_path)[-1]


def test_prune_absent_cache(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": TRANSCRIPT}, [])
    before = store.read_bytes()
    assert main(["enrich", "--prune"]) == 0
    assert capsys.readouterr().out == "Pruned 0 cache entries\n"
    assert not (tmp_path / ".mnv" / "enrich-cache").exists()
    assert not calls(tmp_path)
    assert store.read_bytes() == before


@pytest.mark.parametrize("external", [False, True], ids=["internal", "external"])
def test_prune_collection_links(tmp_path, monkeypatch, capsys, offline_network, external):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": TRANSCRIPT},
                          [REPLIES["segment"], REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    capsys.readouterr()
    live = cache_snapshot(tmp_path)
    assert live
    orphan = cache_entries(tmp_path)[0].with_name("f" * 64 + ".json")
    orphan.write_text(json.dumps({"source": "e" * 64}))
    before = cache_snapshot(tmp_path)
    assert orphan.name in before
    collection = store.parent
    if external:
        outside = tmp_path / "outside"
        outside.mkdir()
        (collection.parent / "linked").symlink_to(outside, target_is_directory=True)
        assert main(["enrich", "--prune"]) == 1
        output = capsys.readouterr()
        assert not output.out
        (line,) = output.err.splitlines()
        assert line.startswith("mnv: error:") and "linked" in line
        assert cache_snapshot(tmp_path) == before
    else:
        (collection.parent / "report%2F.txt").touch()
        nested = collection.parent / "nested"
        nested.mkdir()
        moved = collection.rename(nested / collection.name)
        collection.symlink_to(moved, target_is_directory=True)
        assert main(["enrich", "--prune"]) == 0
        assert capsys.readouterr().out == "Pruned 1 cache entries\n"
        assert cache_snapshot(tmp_path) == live


def test_prune_keeps_shared_inputs_and_obsolete_models(tmp_path, monkeypatch, capsys, offline_network):
    unique = "Omar: Separate meeting.\n"
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": TRANSCRIPT, "b.txt": unique},
                          [REPLIES["segment"], REPLIES["meeting"]] * 3)
    assert main(["enrich"]) == 0
    capsys.readouterr()
    original = cache_snapshot(tmp_path)
    assert len(original) == 4
    change_model(tmp_path)
    assert main(["enrich", "--meeting", "a"]) == 0
    capsys.readouterr()
    assert len(cache_entries(tmp_path)) == 6

    path = tmp_path / "mnv.yaml"
    config = yaml.safe_load(path.read_text())
    config["collections"]["finance"] = {}
    config["routing"]["rules"].append({"folder": "finance/", "collection": "finance"})
    path.write_text(yaml.safe_dump(config))
    folder = tmp_path / "meetings" / "finance"
    folder.mkdir()
    (folder / "copy.txt").write_text(TRANSCRIPT)
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    capsys.readouterr()
    assert main(["enrich", "--prune"]) == 0
    assert capsys.readouterr().out == "Pruned 0 cache entries\n"
    assert len(cache_entries(tmp_path)) == 6
    (tmp_path / "meetings" / "eng" / "a.txt").unlink()
    (tmp_path / "meetings" / "eng" / "b.txt").unlink()
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    capsys.readouterr()
    finance = tmp_path / "index" / "finance" / "layers.duckdb"
    del config["collections"]["finance"]
    config["routing"]["rules"].pop()
    path.write_text(yaml.safe_dump(config))
    before = {p: p.read_bytes() for p in (store, finance)}
    calls_before = calls(tmp_path)
    cache_before = cache_snapshot(tmp_path)
    assert main(["enrich", "--collection", "eng", "--prune"]) == 0
    assert capsys.readouterr().out == "Pruned 2 cache entries\n"
    survivors = cache_snapshot(tmp_path)
    assert len(survivors) == 4
    # Old model entries for the still-stored meeting remain, as do new ones.
    assert len(set(survivors) & set(original)) == 2
    assert all(cache_before[name] == data for name, data in survivors.items())
    assert calls(tmp_path) == calls_before
    assert {p: p.read_bytes() for p in before} == before


def test_filtered_segment_rechecks_after_other_segment_names_person(
    tmp_path, monkeypatch, capsys, offline_network,
):
    topics = (FIXTURES.parent / "topics.txt").read_text()
    first, second, third, summary = REPLIES["topics"]
    commitment = {"type": "commitment", "who": "Mira", "what": "Water the garden",
                  "first_utterance": 1, "last_utterance": 1}
    first = {**first, "items": [commitment]}
    store = setup_project(tmp_path, monkeypatch, capsys, {"topics.txt": topics},
                          [first, second, third, summary, first, third, summary])
    assert main(["enrich"]) == 0
    assert "1 items dropped" in capsys.readouterr().out
    path = tmp_path / "meetings" / "eng" / "topics.txt"
    path.write_text(topics.rstrip() + " Mira attended.\n")
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert main(["enrich"]) == 0
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        assert conn.execute("SELECT segment_id, speaker, text FROM items").fetchall() == [
            ("topics#s01", "Mira", "Water the garden")]
    assert len(calls(tmp_path)) == 6
    assert "Write a segment title" in calls(tmp_path)[-1]


def test_shared_summary_survives_removal_of_first_meeting(tmp_path, monkeypatch, capsys, offline_network):
    files = {"a.txt": "Anna: Review the plan.", "b.txt": "Omar: Prepare the release."}
    setup_project(tmp_path, monkeypatch, capsys, files,
                  [REPLIES["segment"], REPLIES["meeting"], REPLIES["segment"]])
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 3
    assert len(cache_entries(tmp_path)) == 3
    (tmp_path / "meetings" / "eng" / "a.txt").unlink()
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert main(["enrich", "--prune"]) == 0
    assert len(cache_entries(tmp_path)) == 2
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 3

def test_legacy_summary_is_reused_under_zero_budget(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": TRANSCRIPT},
                          [REPLIES["segment"], REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    config = load_config(tmp_path / "mnv.yaml")
    cache = enrich_cache.EnrichCache(config.data_dir / "enrich-cache", config.models["summarize"])
    meeting, = read_meetings(store)
    prompt = meeting_prompt(meeting, [REPLIES["segment"]])
    (cache.directory / f"{cache.key(enrich_cache.digest(prompt), prompt, MEETING_SCHEMA).key}.json").unlink()
    legacy_key = cache.key(meeting_source(meeting), prompt, MEETING_SCHEMA)
    cache.write(legacy_key, REPLIES["meeting"])
    segment, = meeting.segments
    segment_key = cache.key(
        segment_source(meeting, segment), segment_prompt(meeting, segment), SEGMENT_SCHEMA,
    )
    identities = [[segment_key.key, REPLIES["segment"]]]
    old_digest = enrich_cache.digest([identities, legacy_key.key, REPLIES["meeting"]])
    with closing(duckdb.connect(str(store))) as conn:
        conn.execute("UPDATE enrichment_state SET cache_digest = ?", [old_digest])
    before = store.read_bytes()

    def unexpected_embed(*_args):
        pytest.fail("legacy cache replay must not re-embed an unchanged meeting")

    monkeypatch.setattr(HashEmbedder, "embed", unexpected_embed)
    assert main(["enrich", "--dry-run"]) == 0
    assert "Planned 0 calls, 0 input tokens" in capsys.readouterr().out
    path = tmp_path / "mnv.yaml"
    settings = yaml.safe_load(path.read_text())
    settings["enrich"] = {"max_calls": 0}
    path.write_text(yaml.safe_dump(settings))
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 2
    assert store.read_bytes() == before



@pytest.mark.parametrize("segment_reply", ["segment", "mixed"])
def test_whitespace_edit_reuses_validated_prompt(tmp_path, monkeypatch, capsys, offline_network,
                                                segment_reply):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": TRANSCRIPT},
                          [REPLIES[segment_reply], REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    notes = read_notes(store)
    path = tmp_path / "meetings" / "eng" / "a.txt"
    path.write_text(TRANSCRIPT.replace("decided to", "decided  to"))
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert main(["enrich", "--prune"]) == 0
    assert main(["enrich", "--dry-run"]) == 0
    assert "Planned 0 calls, 0 input tokens" in capsys.readouterr().out
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 2
    assert read_notes(store) == notes


@pytest.mark.parametrize("segment_reply", ["segment", "mixed"])
def test_replay_cache_from_before_whitespace_normalization(
    tmp_path, monkeypatch, capsys, offline_network, segment_reply,
):
    transcript = TRANSCRIPT.replace("decided to", "decided  to")
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": transcript},
                          [REPLIES[segment_reply], REPLIES["meeting"]])
    with monkeypatch.context() as old:
        old.setattr("mnv.enrich.segment_source", lambda m, s, **kwargs: enrich_cache.digest(
            ["segment", m.date, [], s.utterances]))
        assert main(["enrich"]) == 0
    before = store.read_bytes()
    capsys.readouterr()
    assert main(["enrich", "--prune"]) == 0
    assert capsys.readouterr().out == "Pruned 0 cache entries\n"
    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == "Planned 0 calls, 0 input tokens\n"
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 2
    assert store.read_bytes() == before


@pytest.mark.parametrize("upgrade", [False, True], ids=["current", "structured-cache-upgrade"])
def test_speaker_text_boundary_edit_reuses_rendered_prompt(tmp_path, monkeypatch, capsys, offline_network, upgrade):
    transcript = (FIXTURES.parent / "formats" / "teams.vtt").read_text()
    original = transcript.replace("<v Tomas Berg>The R", "<v Tomas Berg: Release>The R")
    edited = transcript.replace("<v Tomas Berg>The R", "<v Tomas Berg>Release: The R")
    store = setup_project(tmp_path, monkeypatch, capsys, {"teams.vtt": original},
                          [REPLIES["segment"], REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    published = read_notes(store)
    assert published[1] == [("teams", REPLIES["meeting"]["summary"])]
    meeting, = read_meetings(store)
    segment, = meeting.segments
    prompt = segment_prompt(meeting, segment)

    if upgrade:
        config = load_config(tmp_path / "mnv.yaml")
        cache = enrich_cache.EnrichCache(config.data_dir / "enrich-cache", config.models["summarize"])
        current = cache.key(enrich_cache.digest(prompt), prompt, SEGMENT_SCHEMA)
        cache.write(cache.key(segment_source(meeting, segment), prompt, SEGMENT_SCHEMA), REPLIES["segment"])
        (cache.directory / f"{current.key}.json").unlink()
        assert main(["enrich"]) == 0
        assert len(calls(tmp_path)) == 2

    (tmp_path / "meetings" / "eng" / "teams.vtt").write_text(edited)
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    updated, = read_meetings(store)
    changed, = updated.segments
    assert changed.utterances != segment.utterances
    assert segment_prompt(updated, changed) == prompt
    assert read_notes(store)[1] == []

    path = tmp_path / "mnv.yaml"
    settings = yaml.safe_load(path.read_text())
    settings["enrich"] = {"max_calls": 0}
    path.write_text(yaml.safe_dump(settings))
    assert main(["enrich", "--prune"]) == 0
    assert main(["enrich", "--dry-run"]) == 0
    assert "Planned 0 calls, 0 input tokens" in capsys.readouterr().out
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 2
    assert read_notes(store) == published


@pytest.mark.parametrize("malformed", [
    pytest.param({"type": "decision", "text": "Delay the release.", "last_utterance": 1},
                 id="missing-start"),
    pytest.param({"type": "decision", "text": "Delay the release.",
                  "first_utterance": 0, "last_utterance": 1}, id="nonpositive-start"),
    pytest.param({"type": "decision", "first_utterance": 999, "last_utterance": 999},
                 id="missing-text-outside-meeting"),
    pytest.param({"type": "commitment", "who": "Absent Person", "what": "Send notes.",
                  "first_utterance": 1, "last_utterance": 1, "due_phrase": 42},
                 id="malformed-commitment-with-absent-person"),
])
def test_boundary_replay_after_permanent_item_rejection(
    tmp_path, monkeypatch, capsys, offline_network, malformed,
):
    transcript = (FIXTURES.parent / "formats" / "teams.vtt").read_text()
    original = transcript.replace("<v Tomas Berg>The R", "<v Tomas Berg: Release>The R")
    edited = transcript.replace("<v Tomas Berg>The R", "<v Tomas Berg>Release: The R")
    decision = {"type": "decision", "text": "Proceed with the release.",
                "first_utterance": 1, "last_utterance": 1}
    reply = {**REPLIES["segment"], "items": [decision, malformed]}
    store = setup_project(tmp_path, monkeypatch, capsys, {"teams.vtt": original},
                          [reply, REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    query = "SELECT item_id, type, text FROM items"
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        published, = conn.execute(query).fetchall()
    assert published[0] and published[1:] == ("decision", decision["text"])
    initial_calls = calls(tmp_path)
    assert len(initial_calls) == 2
    meeting, = read_meetings(store)
    segment, = meeting.segments

    (tmp_path / "meetings" / "eng" / "teams.vtt").write_text(edited)
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    updated, = read_meetings(store)
    changed, = updated.segments
    assert changed.utterances != segment.utterances
    assert segment_prompt(updated, changed) == segment_prompt(meeting, segment)
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        if ("items",) in conn.execute("SHOW TABLES").fetchall():
            assert conn.execute(query).fetchall() == []

    path = tmp_path / "mnv.yaml"
    settings = yaml.safe_load(path.read_text())
    settings["enrich"] = {"max_calls": 0}
    path.write_text(yaml.safe_dump(settings))
    capsys.readouterr()
    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == "Planned 0 calls, 0 input tokens\n"
    assert calls(tmp_path) == initial_calls
    assert main(["enrich"]) == 0
    assert calls(tmp_path) == initial_calls
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        assert conn.execute(query).fetchall() == [published]


@pytest.mark.parametrize(("clean_first", "edit"), [
    pytest.param(False, False, id="two-commitments"),
    pytest.param(True, False, id="clean-first"),
    pytest.param(True, True, id="clean-first-edited"),
])
def test_identical_prompts_retain_each_meetings_valid_commitment(
    tmp_path, monkeypatch, capsys, offline_network, clean_first, edit,
):
    transcript = (FIXTURES.parent / "formats" / "teams.vtt").read_text()
    transcript = transcript.replace("<v Tomas Berg>See", "<v Paul: Chair>See" if edit else "<v Paul>See")
    files = {
        "a.vtt": transcript.replace("<v Tomas Berg>The R", "<v Tomas Berg: Release>The R"),
        "b.vtt": transcript.replace("<v Tomas Berg>The R", "<v Tomas Berg>Release: The R"),
    }

    def reply(speaker):
        commitment = {"type": "commitment", "who": speaker, "what": "Check release",
                      "first_utterance": 3, "last_utterance": 3}
        malformed = {"type": "decision", "text": "Delay the release.", "last_utterance": 3}
        return {**REPLIES["segment"], "items": [commitment, malformed]}

    first = reply("Tomas Berg: Release")
    second = reply("Tomas Berg")
    if clean_first:
        first["items"].pop()
        second["items"][0] = {"type": "decision", "text": "Proceed", "first_utterance": 3, "last_utterance": 3}
    store = setup_project(tmp_path, monkeypatch, capsys, files, [first, REPLIES["meeting"], second])
    assert main(["enrich"]) == 0
    initial_calls = calls(tmp_path)
    assert len(initial_calls) == 3
    assert initial_calls[0] == initial_calls[2]
    expected = [
        ("a#s01", "Tomas Berg: Release", "Check release"),
        ("b#s01", None, "Proceed") if clean_first else ("b#s01", "Tomas Berg", "Check release"),
    ]
    query = "SELECT * FROM items ORDER BY segment_id"
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        published = conn.execute(query).fetchall()
        assert conn.execute("SELECT segment_id, speaker, text FROM items ORDER BY segment_id").fetchall() == expected

    path = tmp_path / "mnv.yaml"
    settings = yaml.safe_load(path.read_text())
    settings["enrich"] = {"max_calls": 0}
    path.write_text(yaml.safe_dump(settings))
    if edit:
        original, = read_meetings(store, "b")
        edited = files["b.vtt"].replace("<v Paul: Chair>See", "<v Paul>Chair: See")
        (tmp_path / "meetings" / "eng" / "b.vtt").write_text(edited)
        assert main(["sync"]) == 0
        assert main(["build"]) == 0
        updated, = read_meetings(store, "b")
        assert updated.segments[0].utterances != original.segments[0].utterances
        assert segment_prompt(updated, updated.segments[0]) == segment_prompt(original, original.segments[0])
        with closing(duckdb.connect(str(store), read_only=True)) as conn:
            assert conn.execute(query).fetchall() == published[:1]
        assert main(["enrich", "--prune"]) == 0
    capsys.readouterr()
    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == "Planned 0 calls, 0 input tokens\n"
    assert main(["enrich"]) == 0
    assert calls(tmp_path) == initial_calls
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        assert conn.execute("SELECT segment_id, speaker, text FROM items ORDER BY segment_id").fetchall() == expected
        assert conn.execute(query).fetchall() == published


@pytest.mark.parametrize("boundaries, restore, fallback", [
    ([(": Release: Chair", ""), (": Release", "Chair: "), ("", "Release: Chair: ")], 1, False),
    ([(": Release", ""), ("", "Release: ")], 0, False),
    ([(": Release: Chair", ""), (": Release", "Chair: "), ("", "Release: Chair: ")], 2, True),
], ids=["overlapping-speakers", "decision-after-commitment", "fallback-hit"])
def test_restore_partial_reply_after_boundary_edits(
    tmp_path, monkeypatch, capsys, offline_network, boundaries, restore, fallback,
):
    transcript = (FIXTURES.parent / "formats" / "teams.vtt").read_text()
    transcript = transcript.replace("<v Tomas Berg>See", "<v Paul: Chair>See")
    versions = []
    replies = []
    for index, (suffix, prefix) in enumerate(boundaries):
        speaker = "Tomas Berg" + suffix
        versions.append(transcript.replace("<v Tomas Berg>The R", f"<v {speaker}>{prefix}The R"))
        items = [{"type": "decision", "text": "Delay", "last_utterance": 3}]
        decision_only = index == (2 if fallback else 1)
        if not decision_only or restore == 1:
            items.append({"type": "commitment", "who": speaker, "what": "Check release",
                          "first_utterance": 3, "last_utterance": 3})
        if decision_only:
            items.append({"type": "decision", "text": "Proceed", "first_utterance": 3, "last_utterance": 3})
        replies.append({**REPLIES["segment"], "items": items})
    if fallback:
        versions.insert(2, versions[1].replace("<v Paul: Chair>See", "<v Paul>Chair: See"))
    replies.insert(1, REPLIES["meeting"])
    store = setup_project(tmp_path, monkeypatch, capsys, {"same.vtt": versions[0]}, replies)
    path = tmp_path / "meetings" / "eng" / "same.vtt"

    def rebuild(version):
        path.write_text(version)
        assert main(["sync"]) == 0
        assert main(["build"]) == 0

    def published():
        with closing(duckdb.connect(str(store), read_only=True)) as conn:
            return conn.execute("SELECT type, speaker, text, * FROM items ORDER BY type").fetchall()

    for index, version in enumerate(versions):
        if index:
            rebuild(version)
        assert main(["enrich"]) == 0
        if index == restore:
            original = published()
            expected = [("commitment", "Tomas Berg: Release", "Check release")]
            if restore == 1:
                expected.append(("decision", None, "Proceed"))
            assert [row[:3] for row in original] == expected

    initial_calls = calls(tmp_path)
    assert len(initial_calls) == len(replies)
    assert all(prompt == initial_calls[0] for prompt in initial_calls[2:])
    rebuild(versions[restore])
    config = tmp_path / "mnv.yaml"
    settings = yaml.safe_load(config.read_text())
    settings["enrich"] = {"max_calls": 0}
    config.write_text(yaml.safe_dump(settings))
    capsys.readouterr()
    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == "Planned 0 calls, 0 input tokens\n"
    assert calls(tmp_path) == initial_calls
    assert main(["enrich"]) == 0
    assert calls(tmp_path) == initial_calls
    assert published() == original


def test_identical_prompts_retain_each_meetings_language(tmp_path, monkeypatch, capsys, offline_network):
    english = REPLIES["segment"]
    ukrainian = {"title": "Планування спринту", "summary": "Команда обговорила план тестування.", "items": []}
    # Three shared windows of numbers followed by a topic in each meeting's language.
    shared = ("1. " * 170 + "\n\n") * 3
    files = {
        "a.txt": shared + ((english["summary"] + " ") * 32 + "\n\n") * 4,
        "b.txt": shared + ((ukrainian["summary"] + " ") * 32 + "\n\n") * 4,
    }
    partial = {**ukrainian, "items": [{"type": "decision", "text": "Готово", "last_utterance": 1}]}
    store = setup_project(tmp_path, monkeypatch, capsys, files, [
        english, english, REPLIES["meeting"], partial, ukrainian, {"summary": ukrainian["summary"]},
    ])
    assert main(["enrich"]) == 0
    initial_calls = calls(tmp_path)
    assert len(initial_calls) == 6
    assert initial_calls[0] == initial_calls[3]
    assert "1 items dropped" in capsys.readouterr().out
    notes = read_notes(store)
    assert [row[1] for row in notes[0]] == [english["title"]] * 2 + [ukrainian["title"]] * 2

    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == "Planned 0 calls, 0 input tokens\n"
    assert main(["enrich"]) == 0
    assert calls(tmp_path) == initial_calls
    assert read_notes(store) == notes


@pytest.mark.parametrize("legacy", [False, True], ids=["marked", "unmarked"])
def test_standalone_language_correction_preserves_shared_reply(tmp_path, monkeypatch, capsys, offline_network, legacy):
    english = REPLIES["segment"]
    ukrainian = {"title": "Планування спринту", "summary": "Команда обговорила план тестування.", "items": []}
    shared = (english["summary"] + " " + "1. " * 165 + "\n\n") * 3
    tail = ((ukrainian["summary"] + " ") * 32 + "\n\n") * 4
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": shared + tail, "b.txt": shared}, [
        ukrainian, ukrainian, {"summary": ukrainian["summary"]}, english, REPLIES["meeting"],
    ])
    first, second = read_meetings(store)
    assert len(first.segments) == 2 and len(second.segments) == 1
    assert segment_prompt(first, first.segments[0]) == segment_prompt(second, second.segments[0])
    assert main(["enrich", "--meeting", first.meeting_id]) == 0
    if legacy:
        for path in cache_entries(tmp_path):
            entry = json.loads(path.read_text())
            if entry.pop("multi_segment", None):
                path.write_text(json.dumps(entry))
    assert main(["enrich"]) == 0
    initial_calls = calls(tmp_path)
    assert len(initial_calls) == 5
    notes = read_notes(store)
    assert [row[1] for row in notes[0]] == [ukrainian["title"]] * 2 + [english["title"]]

    path = tmp_path / "mnv.yaml"
    settings = yaml.safe_load(path.read_text())
    settings["enrich"] = {"max_calls": 0}
    path.write_text(yaml.safe_dump(settings))
    capsys.readouterr()
    assert main(["enrich", "--dry-run"]) == 0
    assert capsys.readouterr().out == "Planned 0 calls, 0 input tokens\n"
    assert main(["enrich"]) == 0
    assert calls(tmp_path) == initial_calls
    assert read_notes(store) == notes


@pytest.mark.parametrize("legacy", [False, True], ids=["normalized", "raw"])
def test_replay_structured_segment_cache_under_zero_budget(tmp_path, monkeypatch, capsys, offline_network,
                                                           legacy):
    transcript = TRANSCRIPT.replace("decided to", "decided  to")
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": transcript}, [])
    path = tmp_path / "mnv.yaml"
    settings = yaml.safe_load(path.read_text())
    settings["enrich"] = {"max_calls": 0}
    path.write_text(yaml.safe_dump(settings))
    config = load_config(path)
    cache = enrich_cache.EnrichCache(config.data_dir / "enrich-cache", config.models["summarize"])
    meeting, = read_meetings(store)
    segment, = meeting.segments
    prompt = segment_prompt(meeting, segment)
    key = cache.key(segment_source(meeting, segment, legacy=legacy), prompt, SEGMENT_SCHEMA)
    cache.write(key, REPLIES["segment"])
    summary = meeting_prompt(meeting, [REPLIES["segment"]])
    cache.write(cache.key(meeting_source(meeting, legacy=legacy), summary, MEETING_SCHEMA), REPLIES["meeting"])

    assert main(["enrich", "--prune"]) == 0
    assert main(["enrich", "--dry-run"]) == 0
    assert "Planned 0 calls, 0 input tokens" in capsys.readouterr().out
    assert main(["enrich"]) == 0
    assert calls(tmp_path) == []
    assert read_notes(store)[1] == [("a", REPLIES["meeting"]["summary"])]
