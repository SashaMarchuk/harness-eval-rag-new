"""Manifest and sync coverage for STO-004."""

from contextlib import closing

import pytest

from mnv import gdrive, manifest, sources
from mnv.config import Config, SourceConfig
from mnv.removal_ids import file_key, id_key, path_key


def remove(config, name):
    from mnv.remove import remove_meeting

    remove_meeting(config, name, None, None, True)


def configuration(tmp_path, source):
    return Config({}, frozenset(), frozenset(), data_dir=tmp_path / "data",
                  index_dir=tmp_path / "index", sources={source.name: source})


def test_manifest_edited_and_restored(tmp_path, monkeypatch):
    root = tmp_path / "meetings"
    file = root / "sub" / "zanzibarquartz.txt"
    file.parent.mkdir(parents=True)
    file.write_text("Alice: zanzibarquartz\n")
    other = root / "other.txt"
    other.write_bytes(file.read_bytes())
    config = configuration(tmp_path, SourceConfig("team", "folder", {"path": str(root)}))
    assert not sources.sync(config).failed
    key = path_key(file)
    assert {file_key(config, *row[:2]) for row in manifest.files(config).values() if row["meeting_id"] == "zanzibarquartz"} == {key}
    cache = config.data_dir / "cache" / "team"
    abandoned = cache / ("." + sources.cache_name("sub/zanzibarquartz.txt", ".vtt") + ".tmp")
    abandoned.write_bytes(file.read_bytes())
    notes = abandoned.with_suffix(".notes")
    notes.write_text("personal notes")
    with closing(manifest.open_manifest(config.data_dir)) as conn:
        digest = conn.execute("SELECT sha256 FROM files LIMIT 1").fetchone()[0]
        conn.execute("INSERT INTO classify_scores VALUES (?, 'question', 0.5)", (digest,))
        conn.execute("INSERT INTO duplicate_pairs VALUES ('team', 'other', 'zanzibarquartz', 1)")
        conn.execute("INSERT INTO person_decisions VALUES ('zanzibarquartz', 'team', 'now')")
        conn.execute("INSERT INTO routing VALUES ('zanzibarquartz', 'hold', NULL, 'none', NULL, 'reason', NULL, NULL, 'now')")
        conn.execute("INSERT INTO drive_file_provenance VALUES ('team', 'sub/zanzibarquartz.txt', 0, NULL, NULL)")
    from mnv.remove import remove_meeting

    output = remove_meeting(config, "zanzibarquartz", None, None, True)
    assert f"kept {notes}" in output
    assert notes.read_text() == "personal notes"
    assert manifest.removal_sources(config, id_key("zanzibarquartz")) == {key}
    remove(config, "zanzibarquartz")
    assert len(list(cache.iterdir())) == 2
    with closing(manifest.open_manifest(config.data_dir)) as conn:
        assert manifest.removed_keys(conn) == {key}
        assert conn.execute("SELECT meeting_id FROM files").fetchone()[0] == "other"
        assert conn.execute("SELECT count(*) FROM classify_scores").fetchone()[0] == 1
        for table in ("duplicate_pairs", "person_decisions", "routing", "drive_file_provenance"):
            assert not conn.execute(f"SELECT * FROM {table}").fetchall()
    assert b"zanzibarquartz" not in (config.data_dir / manifest.MANIFEST_FILE).read_bytes()
    file.write_text("Alice: edited\n")
    other.unlink()
    monkeypatch.setattr(sources, "read_bytes", lambda *_: pytest.fail("read removed file"))
    assert "removed\tteam\tsub/zanzibarquartz.txt" in sources.sync(config).lines
    assert manifest.removed_paths(config, [other, file]) == {file: key}
    manifest.restore(config, {key})
    assert not manifest.removed_paths(config, [file])


def test_drive_edited_and_renamed(tmp_path, monkeypatch):
    source = SourceConfig("drive", "gdrive", {"credentials_env": "DRIVE", "folder_ids": ["root"]})
    config = configuration(tmp_path, source)
    monkeypatch.setenv("DRIVE", "fake")
    monkeypatch.setattr(gdrive, "open_drive", lambda _: None)
    listing = gdrive.DriveListing([gdrive.DriveFile("id", "first.txt", "first.txt", "text/plain", None, None)])
    monkeypatch.setattr(gdrive, "list_tree", lambda *_: listing)
    monkeypatch.setattr(gdrive, "fetch", lambda *_: b"Alice: original\n")
    assert not sources.sync(config).failed
    remove(config, "first")
    listing.files[0] = gdrive.DriveFile("id", "second.vtt", "sub/second.vtt", "text/vtt", None, None)
    monkeypatch.setattr(gdrive, "fetch", lambda *_: pytest.fail("downloaded removed file"))
    assert sources.sync(config).lines == ["removed\tdrive\tsub/second.vtt"]


def test_manifest_retry_after_busy_checkpoint(tmp_path, monkeypatch):
    config = configuration(tmp_path, SourceConfig("team", "folder", {"path": str(tmp_path / "meetings")}))
    file = tmp_path / "meetings" / "first.txt"
    file.parent.mkdir()
    file.write_text("Alice: stale\n")
    assert not sources.sync(config).failed
    key = path_key(file)
    monkeypatch.setattr(manifest, "_BUSY_TIMEOUT", 0)
    with closing(manifest.open_manifest(config.data_dir)) as reader:
        reader.execute("BEGIN")
        reader.execute("SELECT * FROM files").fetchall()
        with pytest.raises(manifest.ManifestError, match="checkpoint is busy"):
            remove(config, "first")
    assert manifest.removal_sources(config, id_key("first")) == {key}
    remove(config, "first")
    assert not any(b"stale" in path.read_bytes() for path in config.data_dir.rglob("*") if path.is_file())


def test_manifest_preview_legacy_does_not_migrate(tmp_path):
    config = configuration(tmp_path, SourceConfig("team", "folder", {"path": str(tmp_path / "meetings")}))
    with closing(manifest.open_manifest(config.data_dir)) as conn:
        conn.execute("DROP TABLE removed_meetings")
    path = config.data_dir / manifest.MANIFEST_FILE
    before = path.read_bytes()
    assert manifest.removal_sources(config, id_key("unknown")) == set()
    assert manifest.removed_paths(config, [tmp_path / "first.txt"]) == {}
    assert path.read_bytes() == before
    assert list(config.data_dir.iterdir()) == [path]


def test_manifest_edited_reingest_after_managed_removal(tmp_path, monkeypatch, capsys, offline_network):
    from mnv.cli import main

    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: meetings}}\n"
        "collections: {eng: {}}\n"
        "routing: {rules: [{folder: eng/, collection: eng}]}\n"
    )
    folder = tmp_path / "meetings" / "eng"
    folder.mkdir(parents=True)
    file = folder / "first.txt"
    file.write_text("Alice: a first meeting\n")
    for command in (["sync"], ["build"], ["remove", "first", "--yes"]):
        assert main(command) == 0, capsys.readouterr()
    capsys.readouterr()
    file.write_text("Alice: a changed meeting\n")
    for command in (["sync"], ["build"], ["ingest", str(folder), "--store", "direct"]):
        assert main(command) == 0, capsys.readouterr()
        assert "removed" in capsys.readouterr().out
    assert not (tmp_path / "direct" / "layers.duckdb").exists()
    assert main(["ingest", str(file), "--store", "direct"]) == 0
    capsys.readouterr()
    assert main(["sync"]) == 0
    assert "new" in capsys.readouterr().out
    assert main(["build"]) == 0
    assert "removed" not in capsys.readouterr().out


def test_build_reports_one_removal_summary(tmp_path, monkeypatch, capsys, offline_network):
    from mnv.cli import main

    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: meetings}}\n"
        "collections: {eng: {}}\n"
        "routing: {rules: [{folder: eng/, collection: eng}]}\n"
    )
    folder = tmp_path / "meetings" / "eng"
    folder.mkdir(parents=True)
    for name in ("first", "second"):
        (folder / f"{name}.txt").write_text(f"Alice: a {name} meeting\n")
    for command in (["sync"], ["build"], ["remove", "first", "--yes"], ["remove", "second", "--yes"]):
        assert main(command) == 0, capsys.readouterr()
    capsys.readouterr()
    assert main(["build"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line for line in lines if line.startswith("removed")] == [
        "removed: 2 meetings stay out. Ingest a file by name to store it again."
    ]
