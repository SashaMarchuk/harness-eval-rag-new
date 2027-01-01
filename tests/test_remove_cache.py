"""Offline removal controls for shared caches and all managed files."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import duckdb
import pytest
import yaml
from test_enrich_cli import FIXTURES, REPLIES, setup_project

from mnv import enrich, local_translation, remove_cache
from mnv.cli import main
from mnv.config import load_config
from mnv.enrich_cache import digest
from mnv.enrich_store import read_meetings
from mnv.path_checks import PathError
from mnv.role_chat import Recording

MARKER = "zanzibarquartz"
SOURCE = f"# {MARKER}\nAda: La próxima reunión será el lunes por la mañana en {MARKER}.\n"
SURVIVOR = "# Release\nAnna: We decided to release on Friday.\n"


def _files(folder):
    return {path: path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def _tables(conn, names):
    rows = {}
    for (name,) in names:
        table = conn.execute(f'SELECT * FROM "{name}"')
        columns = [col[0] for col in table.description]
        rows[name] = [dict(zip(columns, row, strict=True)) for row in table.fetchall()]
    return rows


def _store_tables(path):
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        return _tables(conn, conn.execute("SHOW TABLES").fetchall())


def _manifest_tables(path):
    with closing(sqlite3.connect(path)) as conn:
        return _tables(conn, conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall())


def _survivors(tables):
    segments = {row["segment_id"] for row in tables["segments"] if row["meeting_id"] == "keep"}
    docs = {(row["item_type"], row["item_id"]) for row in tables["term_docs"] if row["meeting_id"] == "keep"}
    rows = {}
    for table, entries in tables.items():
        if table == "removed_meetings":
            continue
        if table == "segment_notes":
            entries = [row for row in entries if row["segment_id"] in segments]
        elif table == "terms":
            entries = [row for row in entries if (row["item_type"], row["item_id"]) in docs]
        elif table == "store_info":
            entries = [row for row in entries if not row["key"].endswith(":" + MARKER)]
        else:
            entries = [row for row in entries if row["meeting_id"] == "keep"]
        rows[table] = sorted(entries, key=repr)
    return rows


def test_no_bytes_left(tmp_path, monkeypatch, capsys, offline_network):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: f"The next meeting is at {MARKER}.")
    segment = {
        "title": "Meeting plan",
        "summary": f"The next meeting is at {MARKER}.",
        "items": [{"type": "decision", "first_utterance": 1, "last_utterance": 1, "text": f"Meet at {MARKER}"}],
    }
    replies = iter([REPLIES["segment"], REPLIES["meeting"], segment, {"summary": segment["summary"]}])
    monkeypatch.setattr(enrich, "_summarize", lambda *args: next(replies))
    Path("mnv.yaml").write_text(
        "language: {mode: english}\n"
        "models:\n"
        "  embed: {type: hash}\n"
        "  translate: {type: local}\n"
        "  summarize: {type: command, argv: [unused]}\n"
        "sources: {team: {type: folder, path: meetings}}\n"
        "collections: {eng: {}}\n"
        "routing: {rules: [{folder: eng/, collection: eng}]}\n"
    )
    store = Path("index/eng/layers.duckdb")
    folder = Path("meetings/eng")
    folder.mkdir(parents=True)
    (folder / "keep.txt").write_text(SURVIVOR)
    (folder / f"{MARKER}.txt").write_text(SOURCE)
    for command in ("sync", "build", "enrich"):
        assert main([command]) == 0, capsys.readouterr()
    data = Path(".mnv")
    manifest = data / "manifest.sqlite"
    enrichment = data / "enrich-cache"
    translations = Path("index/.translations")
    marker = MARKER.encode()
    original = _files(Path("meetings"))
    for folder in (data / "cache", translations, enrichment):
        assert any(marker in payload for payload in _files(folder).values()), folder
    assert marker in manifest.read_bytes()
    manifest_before = _manifest_tables(manifest)
    assert MARKER in repr(manifest_before)
    before = _store_tables(store)
    assert MARKER in repr(before)
    assert any(MARKER in row["title"] for row in before["meetings"])
    assert MARKER in repr(before["meeting_notes"])
    assert MARKER in repr(before["items"])
    legacy = Path("index/index.json")
    legacy.write_text(json.dumps({"version": 1, "params": {}, "meetings": [MARKER], "chunks": [], "postings": {}}))
    capsys.readouterr()
    assert main(["remove", MARKER, "--collection", "eng", "--yes"]) == 0
    assert str(legacy) in capsys.readouterr().out
    assert not legacy.exists()
    for folder in (data, Path("index")):
        for path, payload in _files(folder).items():
            assert marker not in payload, path
            assert marker not in path.name.encode(), path
    after = _store_tables(store)
    assert MARKER not in repr(after)
    manifest_after = _manifest_tables(manifest)
    assert MARKER not in repr(manifest_after)
    assert _survivors(before) == _survivors(after)
    for table in ("files", "routing"):
        assert [row for row in manifest_before[table] if row["meeting_id"] == "keep"] == manifest_after[table]
    assert _files(Path("meetings")) == original


def test_cache_owners(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(
        tmp_path, monkeypatch, capsys, {"keep.txt": SURVIVOR, "gone.txt": SOURCE},
        [REPLIES["segment"], REPLIES["meeting"]],
    )
    config = load_config()
    folder = config.data_dir / "enrich-cache"
    folder.mkdir()
    recording = Recording(folder, record=True)
    recording.save(digest("recording"), MARKER, config)
    original = recording.path.read_bytes()
    live = enrich.meeting_sources(read_meetings(store, "keep")[0])
    gone = enrich.meeting_sources(read_meetings(store, "gone")[0])
    assert live.isdisjoint(gone)
    for key in live:
        (folder / f"{key}.json").write_text(json.dumps({"source": key, "reply": REPLIES["segment"]}))
    shared = folder / f"{digest('shared')}.json"
    shared.write_text(json.dumps({
        "source": digest("summary"), "owners": sorted(live | gone), "reply": REPLIES["meeting"],
    }))
    for key in gone:
        (folder / f"{key}.json").write_text(json.dumps({"source": key, "reply": REPLIES["segment"]}))
    (folder / "tmp-partial").write_text(MARKER)
    (folder / f"{digest('broken')}.json").write_text("{")
    (folder / f"{digest('missing')}.json").write_text(json.dumps({"reply": REPLIES["meeting"]}))
    (folder / f"{digest('empty')}.json").write_text(json.dumps({
        "source": min(live), "owners": [], "reply": REPLIES["meeting"],
    }))
    (folder / f"{digest('bad-reply')}.json").write_text(json.dumps({
        "source": min(live), "reply": {"unknown": MARKER},
    }))
    (folder / f"{digest('bad-owners')}.json").write_text(json.dumps({
        "source": min(live), "owners": [min(live), None], "reply": REPLIES["meeting"],
    }))
    deletions, kept, updates = remove_cache.inventory(config, {store.parent}, {store.parent: {"gone"}}, {})
    assert {folder / "tmp-partial", recording.path} <= kept
    remove_cache.cleanup(deletions, updates)
    assert set(folder.iterdir()) == {shared, recording.path, folder / "tmp-partial"} | {folder / f"{key}.json" for key in live}
    assert recording.path.read_bytes() == original
    assert json.loads(shared.read_text())["owners"] == sorted(live)


def test_cache_owners_do_not_follow_links(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    outside = tmp_path / "original"
    outside.mkdir()
    original = outside / "source.txt"
    original.write_text(SOURCE)
    cache = tmp_path / "store" / ".translations"
    cache.parent.mkdir()
    cache.symlink_to(outside, target_is_directory=True)
    with pytest.raises(PathError):
        remove_cache.inventory(load_config(), {cache.parent}, {cache.parent: {"gone"}}, None)
    assert original.read_text() == SOURCE


def test_cache_owners_explicit_store_is_local(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("collections: {eng: {}}\n")
    config = load_config()
    selected = Path("standalone")
    keep = [Path("index/.translations"), Path("index/eng/.translations"), Path(".mnv/enrich-cache")]
    for directory in [selected / ".translations", *keep]:
        directory.mkdir(parents=True)
        (directory / "older").write_text(MARKER)
        (directory / ("a" * 64)).write_text(MARKER)
    deletions, kept, updates = remove_cache.inventory(config, {selected}, {selected: {"gone"}}, None)
    assert selected / ".translations/older" in kept
    remove_cache.cleanup(deletions, updates)
    assert _files(selected) == {selected / ".translations/older": MARKER.encode()}
    for folder in keep:
        assert (folder / "older").read_text() == MARKER
        assert (folder / ("a" * 64)).read_text() == MARKER


def test_cache_owners_across_collections(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"gone.txt": SOURCE}, [])
    settings = Path("mnv.yaml")
    config = yaml.safe_load(settings.read_text())
    config["collections"]["other"] = {}
    config["routing"]["rules"].append({"folder": "other/", "collection": "other"})
    settings.write_text(yaml.safe_dump(config))
    folder = Path("meetings/other")
    folder.mkdir()
    (folder / "keep.txt").write_text((FIXTURES.parent / "topics.txt").read_text())
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    other = Path("index/other")
    survivor = read_meetings(other / "layers.duckdb", "keep")[0]
    assert len(survivor.segments) > 1
    digest_owner = digest([digest(enrich.segment_prompt(survivor, s)) for s in survivor.segments])
    cache = Path(".mnv/enrich-cache")
    cache.mkdir()
    shared = cache / f"{digest('summary')}.json"
    shared.write_text(json.dumps({
        "source": digest("summary"), "reply": REPLIES["meeting"],
        "owners": [digest_owner, *(digest(i) for i in range(1000))],
    }))
    for root in (store.parent, other, Path("index")):
        translations = root / ".translations"
        translations.mkdir()
        (translations / "tmp-abandoned").write_text(MARKER)
        (translations / ("a" * 64)).write_text(MARKER)
    roots = {store.parent, other, Path("index")}
    deletions, kept, updates = remove_cache.inventory(load_config(), roots, {store.parent: {"gone"}}, {})
    remove_cache.cleanup(deletions, updates)
    assert json.loads(shared.read_text())["owners"] == [digest_owner]
    for root in roots:
        assert _files(root / ".translations") == {root / ".translations/tmp-abandoned": MARKER.encode()}
        assert root / ".translations/tmp-abandoned" in kept


def test_old_translation(tmp_path, monkeypatch, capsys, offline_network):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    replies = iter(["First meeting at amberpeak.", "Second meeting at silverpeak."])
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: next(replies))
    Path("mnv.yaml").write_text(
        "language: {mode: english}\n"
        "models: {embed: {type: hash}, translate: {type: local}}\n"
        "index_dir: index\n"
    )
    path = Path("one.txt")
    recording = Path("recording.json")
    for marker in ("amberpeak", "silverpeak"):
        path.write_text(SOURCE.replace(MARKER, marker))
        assert main(["ingest", str(path), "--record", str(recording)]) == 0, capsys.readouterr()
    cache = Path("index/.translations")
    payloads = _files(cache).values()
    assert all(any(marker in payload for payload in payloads) for marker in (b"amberpeak", b"silverpeak"))
    before = _files(recording)
    assert main(["remove", "one", "--yes"]) == 0
    assert "--record" in capsys.readouterr().out
    assert not _files(cache)
    assert _files(recording) == before


def test_recording_inside_translation_cache(tmp_path, monkeypatch, capsys, offline_network):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: "A translated meeting.")
    Path("mnv.yaml").write_text(
        "language: {mode: english}\n"
        "models: {embed: {type: hash}, translate: {type: local}}\n"
        "index_dir: index\n"
    )
    Path("one.txt").write_text(SOURCE)
    cache = Path("index/.translations")
    assert main(["ingest", "one.txt", "--record", str(cache)]) == 0, capsys.readouterr()
    recording = cache / "replies.jsonl"
    original = recording.read_bytes()
    assert set(cache.iterdir()) - {recording}
    assert main(["remove", "one", "--yes"]) == 0
    assert _files(cache) == {recording: original}


@pytest.mark.parametrize("folder,suffix", [("index/.translations", ""), (".mnv/enrich-cache", ".json")])
def test_reserved_names(tmp_path, monkeypatch, capsys, folder, suffix):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("index_dir: index\n")
    Path("one.txt").write_text(SOURCE)
    assert main(["ingest", "one.txt", "--embedder", "hash"]) == 0
    cache = Path(folder)
    cache.mkdir(parents=True, exist_ok=True)
    reserved = {cache / (char * 64 + suffix) for char in ("a", "F", "2")}
    preserved = {
        cache / (char * length + suffix)
        for char, length in (("a", 63), ("b", 65), ("g", 64))
    }
    preserved.add(cache / ("c" * 64 + suffix + ".bak"))
    if suffix:
        preserved.add(cache / ("d" * 64))
    else:
        preserved.add(cache / ("d" * 64 + ".json"))
    for path in reserved | preserved:
        path.write_text(MARKER)
    directory = cache / ("e" * 64 + suffix)
    directory.mkdir()
    capsys.readouterr()
    assert main(["remove", "one", "--yes"]) == 0
    output = capsys.readouterr().out
    assert all(str(path) in output for path in reserved | preserved)
    assert _files(cache) == {path: MARKER.encode() for path in preserved}
    assert directory.is_dir()


@pytest.mark.parametrize("content,legacy", [
    (json.dumps({"version": 1, "params": {}, "meetings": [MARKER], "chunks": [], "postings": {}}), True),
    (json.dumps({"version": 1, "params": {}, "meetings": [MARKER], "chunks": []}), False),
    ("malformed JSON", False),
    ("[]", False),
])
def test_legacy_index(tmp_path, monkeypatch, capsys, content, legacy):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("index_dir: index\n")
    Path("one.txt").write_text(SOURCE)
    assert main(["ingest", "one.txt", "--embedder", "hash"]) == 0
    index = Path("index/index.json")
    index.write_text(content)
    capsys.readouterr()
    assert main(["remove", "one"]) == 1
    assert str(index) in capsys.readouterr().out
    assert index.read_text() == content
    assert main(["remove", "one", "--yes"]) == 0
    output = capsys.readouterr().out
    assert str(index) in output
    if legacy:
        assert not index.exists()
        assert any("removed" in line for line in output.splitlines() if str(index) in line)
    else:
        assert index.read_text() == content


@pytest.mark.parametrize("silent", [False, True])
def test_cached_copy_remains(tmp_path, monkeypatch, capsys, silent):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("sources: {team: {type: folder, path: originals}}\n")
    source = Path("originals/one.txt")
    source.parent.mkdir()
    source.write_text(SOURCE)
    assert main(["sync"]) == 0
    cached, = _files(Path(".mnv/cache"))
    unlink = Path.unlink

    def refuse(path, *args, **kwargs):
        if path.resolve() != cached.resolve():
            return unlink(path, *args, **kwargs)
        if not silent:
            raise PermissionError(f"cannot delete {path}")

    capsys.readouterr()
    with monkeypatch.context() as patch:
        patch.setattr(Path, "unlink", refuse)
        assert main(["remove", "one", "--yes"]) == 1
    output = capsys.readouterr()
    assert str(cached) in output.err + output.out
    assert cached.exists()
    assert main(["remove", "one", "--yes"]) == 0
    assert not cached.exists()
    assert source.read_text() == SOURCE


def test_stale_source_cache_names(tmp_path, monkeypatch, capsys):
    from mnv.sources import cache_name

    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("sources: {team: {type: folder, path: originals}}\n")
    originals = Path("originals")
    originals.mkdir()
    (originals / "one.txt").write_text(SOURCE)
    (originals / "keep.txt").write_text(SURVIVOR)
    assert main(["sync"]) == 0
    cache = Path(".mnv/cache/team")
    live = cache / cache_name("keep.txt", ".txt")
    before = live.read_bytes()
    stale = cache / cache_name("one.txt", ".vtt")
    retained = cache / (stale.stem + ".notes")
    stale.write_text(MARKER)
    retained.write_text("user notes")
    other = cache / ("a" * 16 + ".txt")
    other.write_text("unrelated user notes")
    capsys.readouterr()
    assert main(["remove", "one", "--yes"]) == 0
    output = capsys.readouterr().out
    assert str(stale) in output and str(retained) in output
    assert _files(cache) == {live: before, retained: b"user notes", other: b"unrelated user notes"}
