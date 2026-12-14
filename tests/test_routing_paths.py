"""The path a `folder` rule reads, for folder files and uploads (COL-001, D-07, resolution 6).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
(Requirement COL-001, scenario "Condition forms").

`folder` is a literal prefix of the path inside a source: the relative path for a folder
source. A file added with `mnv add` lies in no source, so it has no path and a `folder`
rule never matches it, whatever its absolute path holds. Drive paths are tested in
tests/test_gdrive.py.
"""

import sqlite3
from contextlib import closing
from pathlib import Path

import duckdb
import pytest

from mnv.cli import main

CONFIG = """sources:
  team:
    type: folder
    path: meetings
collections:
  eng: {{}}
  finance: {{}}
routing:
  rules:
{rules}"""


def _write_config(tmp_path: Path, *rules: str) -> None:
    text = CONFIG.format(rules="".join(f"    - {rule}\n" for rule in rules))
    (tmp_path / "mnv.yaml").write_text(text, encoding="utf-8")


def _write(tmp_path: Path, relative: str, text: str) -> Path:
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _run(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _ok(capsys, *args: str) -> list[str]:
    code, out, err = _run(capsys, *args)
    assert (code, err) == (0, [])
    return out


def _manifest(tmp_path: Path) -> sqlite3.Connection:
    return sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")


def _routing(tmp_path: Path) -> dict[str, tuple]:
    with closing(_manifest(tmp_path)) as conn:
        rows = conn.execute(
            "SELECT meeting_id, decision, collection, basis, rule, reason FROM routing"
        ).fetchall()
    return {row[0]: row[1:] for row in rows}


def _stored_ids(tmp_path: Path, collection: str) -> set[str]:
    """Meeting ids of one store, read and closed before the next `main` call."""
    path = tmp_path / "index" / collection / "layers.duckdb"
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        return {row[0] for row in conn.execute("SELECT meeting_id FROM meetings").fetchall()}


@pytest.mark.parametrize("prefix", ["relative", "absolute"])
def test_upload_has_no_folder_but_a_source_rule_matches(tmp_path, monkeypatch, capsys, prefix):
    """Resolution 6: an upload's absolute path never satisfies a `folder` rule (T-39-23)."""
    monkeypatch.chdir(tmp_path)
    # Outside the configured source, under a folder named `eng`: the source file id of
    # the upload is its absolute path, which holds `eng/`.
    path = _write(tmp_path, "uploads/eng/2026-11-03-upload.txt", "Anna: The upload is here.\n")
    folder = "eng/" if prefix == "relative" else f"{path.parent.resolve()}/"
    _write_config(
        tmp_path,
        f"{{folder: {folder!r}, collection: eng}}",
        "{source: upload, collection: finance}",
    )
    _ok(capsys, "add", str(path))
    with closing(_manifest(tmp_path)) as conn:
        key, source_path = conn.execute("SELECT source_file_id, source_path FROM files").fetchone()
    assert key == str(path.resolve())
    assert key.startswith(f"{path.parent.resolve()}/")
    assert source_path is None

    out = _ok(capsys, "build")

    assert _routing(tmp_path) == {
        "2026-11-03-upload": ("collection", "finance", "rule", 2, "rule 2")
    }
    assert "saved: index/finance/layers.duckdb" in out
    assert _stored_ids(tmp_path, "finance") == {"2026-11-03-upload"}
    # Ticket 100, option A: eng gets an empty store.
    assert _stored_ids(tmp_path, "eng") == set()


def test_folder_condition_is_a_literal_prefix(tmp_path, monkeypatch, capsys):
    """COL-001 Condition forms: `eng/` matches `eng/a.txt` only, not a longer or deeper name."""
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, '{folder: "eng/", collection: eng}')
    _write(tmp_path, "meetings/eng/a.txt", "Anna: The deploy pipeline is green.\n")
    _write(tmp_path, "meetings/engineering/b.txt", "Bohdan: The hiring plan moved.\n")
    _write(tmp_path, "meetings/x/eng/c.txt", "Chen: The offsite venue is booked.\n")
    _ok(capsys, "sync")

    out = _ok(capsys, "build")

    assert _routing(tmp_path) == {
        "a": ("collection", "eng", "rule", 1, "rule 1"),
        "b": ("hold", None, "none", None, "no rule matched"),
        "c": ("hold", None, "none", None, "no rule matched"),
    }
    assert _stored_ids(tmp_path, "eng") == {"a"}
    assert out[-1] == "held: 2"


def test_folder_rows_without_a_stored_path_route_by_their_key(tmp_path, monkeypatch, capsys):
    """D-07: a folder file routes by its source file id, with or without a stored path."""
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, '{folder: "eng/", collection: eng}')
    _write(tmp_path, "meetings/eng/a.txt", "Anna: The deploy pipeline is green.\n")
    _write(tmp_path, "meetings/eng/weekly/d.txt", "Dana: The weekly sync moved to Monday.\n")
    _ok(capsys, "sync")
    with closing(_manifest(tmp_path)) as conn:
        paths = dict(conn.execute("SELECT source_file_id, source_path FROM files").fetchall())
        # As for rows synced before this phase.
        conn.execute("UPDATE files SET source_path = NULL")
        conn.commit()
    assert paths == {"eng/a.txt": "eng/a.txt", "eng/weekly/d.txt": "eng/weekly/d.txt"}

    _ok(capsys, "build")

    assert _routing(tmp_path) == {
        "a": ("collection", "eng", "rule", 1, "rule 1"),
        "d": ("collection", "eng", "rule", 1, "rule 1"),
    }
    assert _stored_ids(tmp_path, "eng") == {"a", "d"}
