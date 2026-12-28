import sqlite3
from contextlib import closing

import pytest

from mnv.cli import main
from mnv.config import load_config


@pytest.mark.parametrize(("key", "default"), [
    ("max_file_mb", 50), ("max_unpacked_mb", 200),
    ("max_json_depth", 64), ("max_line_chars", 100000),
])
def test_config(tmp_path, monkeypatch, key, default):
    monkeypatch.chdir(tmp_path)
    assert getattr(load_config(environ={}).limits, key) == default
    (tmp_path / "mnv.yaml").write_text(f"limits: {{{key}: 2}}")
    assert getattr(load_config(environ={}).limits, key) == 2
    env = {f"MNV_LIMITS__{key.upper()}": "3"}
    assert getattr(load_config(environ=env).limits, key) == 3


def test_oversized(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        "sources: {team: {type: folder, path: src}}\nlimits: {max_file_mb: 1}"
    )
    folder = tmp_path / "src"
    folder.mkdir()
    (folder / "big.vtt").write_bytes(b"x" * (2 << 20))
    (folder / "good.txt").write_text("Hello")
    for status in ("new", "unchanged"):
        assert main(["sync"]) == 0
        output = capsys.readouterr()
        assert "refused\tteam\tbig.vtt" in output.out
        assert f"{status}\tteam\tgood.txt" in output.out
        assert output.err.startswith("mnv: error:")
        assert output.err.count("limits.max_file_mb") == 1
        assert len(output.err.splitlines()) == 1
        with closing(sqlite3.connect(".mnv/manifest.sqlite")) as db:
            assert db.execute("SELECT status, cache_path FROM files WHERE name='big.vtt'").fetchone() == (
                "refused", None
            )
    (folder / "big.vtt").unlink()
    assert main(["sync"]) == 0
    assert "removed\tteam\tbig.vtt" in capsys.readouterr().out


def test_existing_manifest(tmp_path, monkeypatch, capsys):
    from mnv.manifest import SCHEMA

    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text("sources: {team: {type: folder, path: src}}")
    folder = tmp_path / "src"
    folder.mkdir()
    (folder / "old.txt").write_text("Hello")
    (tmp_path / ".mnv").mkdir()
    with closing(sqlite3.connect(".mnv/manifest.sqlite")) as db:
        db.executescript(SCHEMA.replace(", 'refused'", ""))
        db.execute("PRAGMA user_version = 2")
        db.execute(
            "INSERT INTO files (source, source_file_id, name, size, sha256, first_sync,"
            " last_sync, status, meeting_id, origin) VALUES "
            "('team','old.txt','old.txt',5,'hash','first','last','new','old-id','sync')"
        )
        db.commit()
    monkeypatch.setenv("MNV_LIMITS__MAX_FILE_MB", "1")
    (folder / "old.txt").write_bytes(b"x" * (2 << 20))
    assert main(["sync"]) == 0
    assert "limits.max_file_mb" in capsys.readouterr().err
    with closing(sqlite3.connect(".mnv/manifest.sqlite")) as db:
        assert db.execute("SELECT status, meeting_id, sha256 FROM files").fetchone() == (
            "refused", "old-id", "hash"
        )
