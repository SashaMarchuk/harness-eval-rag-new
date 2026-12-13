"""`mnv add` registers one transcript file (SRC-004 Upload, SRC-002 refusals).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md
"""

import sqlite3
from pathlib import Path

from mnv.cli import main


def _add(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(["add", *args])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _rows(tmp_path: Path, data_dir: str = ".mnv") -> list[sqlite3.Row]:
    """Manifest rows; none when the manifest was never created."""
    path = tmp_path / data_dir / "manifest.sqlite"
    if not path.exists():
        return []
    conn = sqlite3.connect(path)
    try:
        conn.row_factory = sqlite3.Row
        return conn.execute("SELECT * FROM files ORDER BY source, source_file_id").fetchall()
    finally:
        conn.close()


def _transcript(tmp_path: Path, relative: str, text: str = "Anna: hello\n") -> Path:
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_add_upload_registers_weekly_sync(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = _transcript(tmp_path, "notes/Weekly Sync.txt")
    resolved = str((tmp_path / "notes" / "Weekly Sync.txt").resolve())

    code, out, err = _add(capsys, "notes/Weekly Sync.txt")

    assert (code, err) == (0, [])
    assert out == [f"new\tupload\t{resolved}\tweekly-sync"]
    [row] = _rows(tmp_path)
    assert row["source"] == "upload"
    assert row["source_file_id"] == resolved
    assert row["name"] == "Weekly Sync.txt"
    assert row["origin"] == "add"
    assert row["meeting_id"] == "weekly-sync"
    assert row["status"] == "new"
    assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == path.read_bytes()
