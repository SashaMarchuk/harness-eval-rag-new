"""`mnv route` and `mnv review` (COL-001, COL-003, COL-006, D-01 to D-03).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md

Stores are read only inside `closing(...)` and closed before the next `main` call: DuckDB
keeps one instance per path in a process, so an open connection would hide the swapped
file (39-RESEARCH Pitfall 1).
"""

import sqlite3
from contextlib import closing
from pathlib import Path

import duckdb

from mnv.cli import main

STORE_TABLES = ("meetings", "segments", "windows", "utterances", "term_docs")
MANIFEST_TABLES = ("files", "routing", "person_decisions", "duplicate_pairs", "classify_scores")
CONFIG = """sources:
  team:
    type: folder
    path: meetings
collections:
  eng: {{}}
  finance: {{}}
routing:
  rules:
    - folder: "eng/"
      collection: {first}
    - folder: "finance/"
      collection: {second}
"""
FILES = {
    "eng": {"2026-01-05 standup.txt": "Anna: The deploy pipeline is green again.\n"},
    "finance": {"2026-01-07 budget.txt": "Dana: The quarterly budget is under plan.\n"},
    "other": {"2026-01-09 offsite.txt": "Fay: The offsite venue is booked.\n"},
}
A, B, C = "2026-01-05-standup", "2026-01-07-budget", "2026-01-09-offsite"


def _write_config(tmp_path: Path, first: str = "eng", second: str = "finance") -> None:
    text = CONFIG.format(first=first, second=second)
    (tmp_path / "mnv.yaml").write_text(text, encoding="utf-8")


def _project(tmp_path: Path, monkeypatch, files: dict[str, dict[str, str]] = FILES) -> None:
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path)
    for folder, entries in files.items():
        target = tmp_path / "meetings" / folder
        target.mkdir(parents=True)
        for name, text in entries.items():
            (target / name).write_text(text, encoding="utf-8")


def _run(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _ok(capsys, *args: str) -> list[str]:
    code, out, err = _run(capsys, *args)
    assert (code, err) == (0, [])
    return out


def _store(tmp_path: Path, collection: str) -> Path:
    return tmp_path / "index" / collection / "layers.duckdb"


def _ids(path: Path) -> dict[str, set[str]]:
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        return {
            table: {row[0] for row in conn.execute(f"SELECT meeting_id FROM {table}").fetchall()}
            for table in STORE_TABLES
        }


def _manifest(tmp_path: Path) -> sqlite3.Connection:
    return sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")


def _routing(tmp_path: Path) -> dict[str, tuple]:
    with closing(_manifest(tmp_path)) as conn:
        rows = conn.execute(
            "SELECT meeting_id, decision, collection, basis, rule, reason FROM routing"
        ).fetchall()
    return {row[0]: row[1:] for row in rows}


def _listing(folder: Path) -> list[str]:
    ignored = {"manifest.sqlite-wal", "manifest.sqlite-shm"}
    return sorted(
        path.relative_to(folder).as_posix()
        for path in folder.rglob("*")
        if path.name not in ignored
    )


def _snapshot(tmp_path: Path) -> dict:
    with closing(_manifest(tmp_path)) as conn:
        tables = {
            table: sorted(conn.execute(f"SELECT * FROM {table}").fetchall(), key=repr)
            for table in MANIFEST_TABLES
        }
        version = conn.execute("PRAGMA user_version").fetchone()[0]
    stores = {
        path.relative_to(tmp_path).as_posix(): path.read_bytes()
        for path in sorted((tmp_path / "index").glob("*/layers.duckdb"))
    }
    listings = {name: _listing(tmp_path / name) for name in ("index", ".mnv")}
    return {"tables": tables, "user_version": version, "stores": stores, "listings": listings}


def test_route_prints_and_stores_each_decision(tmp_path, monkeypatch, capsys):
    """D-02: `mnv route` prints one line per file, stores it, and builds no store."""
    _project(tmp_path, monkeypatch)
    _ok(capsys, "sync")

    out = _ok(capsys, "route")

    assert out == [f"{A}\teng\trule 1", f"{B}\tfinance\trule 2", f"{C}\theld\tno rule matched"]
    assert _routing(tmp_path) == {
        A: ("collection", "eng", "rule", 1, "rule 1"),
        B: ("collection", "finance", "rule", 2, "rule 2"),
        C: ("hold", None, "none", None, "no rule matched"),
    }
    assert not (tmp_path / "index").exists()


def test_route_dry_run_changes_nothing(tmp_path, monkeypatch, capsys):
    """COL-003, resolution 7, ticket check 8: a dry run leaves manifest and stores unchanged."""
    _project(tmp_path, monkeypatch)
    _ok(capsys, "sync")
    _ok(capsys, "build")
    before = _snapshot(tmp_path)
    assert before["stores"] and before["tables"]["routing"]
    # routed_at has one-second precision: a distinct clock makes any write visible.
    monkeypatch.setattr("mnv.routing.now_utc", lambda: "2099-01-01T00:00:00+00:00")

    dry = _ok(capsys, "route", "--dry-run")

    assert _snapshot(tmp_path) == before
    assert dry == _ok(capsys, "route")
    assert dry == [f"{A}\teng\trule 1", f"{B}\tfinance\trule 2", f"{C}\theld\tno rule matched"]


def test_dry_run_after_rule_change_shows_new_decisions(tmp_path, monkeypatch, capsys):
    """COL-001 "When routing runs", ticket check 1: the dry run shows, the build applies."""
    _project(tmp_path, monkeypatch)
    _ok(capsys, "sync")
    _ok(capsys, "build")
    _write_config(tmp_path, first="finance", second="eng")

    out = _ok(capsys, "route", "--dry-run")

    assert f"{A}\tfinance\trule 1" in out
    assert f"{B}\teng\trule 2" in out
    assert _routing(tmp_path)[A] == ("collection", "eng", "rule", 1, "rule 1")
    assert _ids(_store(tmp_path, "eng"))["meetings"] == {A}

    _ok(capsys, "build")

    assert _routing(tmp_path)[A] == ("collection", "finance", "rule", 1, "rule 1")
    assert _ids(_store(tmp_path, "finance")) == {table: {A} for table in STORE_TABLES}
    assert all(A not in ids for ids in _ids(_store(tmp_path, "eng")).values())


def test_route_without_a_manifest_creates_nothing(tmp_path, monkeypatch, capsys):
    """Resolution 7: a dry run on a fresh project prints nothing and creates no folder."""
    _project(tmp_path, monkeypatch)

    assert _ok(capsys, "route", "--dry-run") == []
    assert not (tmp_path / ".mnv").exists()
    assert not (tmp_path / "index").exists()
