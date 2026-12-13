"""`mnv sync` over folder sources (SRC-001, SRC-002, SRC-003).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md
"""

import hashlib
import sqlite3
from pathlib import Path

from mnv.cli import main

MANIFEST_COLUMNS = (
    "source",
    "source_file_id",
    "name",
    "modified_time",
    "size",
    "sha256",
    "first_sync",
    "last_sync",
    "status",
    "meeting_id",
)


def _write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "mnv.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _sync(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(["sync", *args])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _rows(tmp_path: Path, data_dir: str = ".mnv") -> list[sqlite3.Row]:
    conn = sqlite3.connect(tmp_path / data_dir / "manifest.sqlite")
    try:
        conn.row_factory = sqlite3.Row
        return conn.execute("SELECT * FROM files ORDER BY source, source_file_id").fetchall()
    finally:
        conn.close()


def _team_source(tmp_path: Path, monkeypatch) -> Path:
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, "sources:\n  team:\n    type: folder\n    path: src\n")
    source = tmp_path / "src"
    source.mkdir()
    return source


def test_sync_twice_reports_new_then_unchanged(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "Weekly Sync.txt").write_text("Anna: hello\n", encoding="utf-8")
    (source / "sub").mkdir()
    (source / "sub" / "Retro.vtt").write_text("WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n", encoding="utf-8")

    code, out, err = _sync(capsys)
    assert code == 0
    assert err == []
    assert out == [
        "new\tteam\tWeekly Sync.txt\tweekly-sync",
        "new\tteam\tsub/Retro.vtt\tretro",
    ]

    code, out, err = _sync(capsys)
    assert code == 0
    assert err == []
    assert out == [
        "unchanged\tteam\tWeekly Sync.txt\tweekly-sync",
        "unchanged\tteam\tsub/Retro.vtt\tretro",
    ]

    rows = _rows(tmp_path)
    assert len(rows) == 2
    assert [row["source_file_id"] for row in rows] == ["Weekly Sync.txt", "sub/Retro.vtt"]
    for row in rows:
        for column in MANIFEST_COLUMNS:
            assert row[column] is not None, column
        content = (source / row["source_file_id"]).read_bytes()
        assert row["source"] == "team"
        assert row["size"] == len(content)
        assert row["sha256"] == hashlib.sha256(content).hexdigest()
        assert row["status"] == "unchanged"
        assert row["first_sync"] <= row["last_sync"]
        assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == content
        assert Path(row["cache_path"]).parent.as_posix() == "cache/team"

    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    finally:
        conn.close()
