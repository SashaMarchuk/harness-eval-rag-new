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
from mnv.embeddings import HashEmbedder
from mnv.providers import ProviderError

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
        monkeypatch.setattr(enrich_cache, "SCHEMA_VERSION", 2)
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
    assert len(calls(tmp_path)) == 4
    assert len(cache_entries(tmp_path)) == 4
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
