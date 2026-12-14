"""`mnv build` across its lifecycle: one collection, failures, removals and stray folders.

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
(COL-003, COL-006) and openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md
(STO-002). Phase 39 context: D-16, D-17, D-18, resolution 1 and resolution 8.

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
BASE_RULES = [
    '{folder: "eng/", collection: eng}',
    '{folder: "finance/", collection: finance}',
]
ENG = {"eng/2026-01-05 eng standup.txt": "Anna: The deploy pipeline is green again.\n"}
FINANCE = {
    "finance/2026-02-01 f1.txt": "Dana: The quarterly budget is under plan.\n",
    "finance/move/2026-02-02 f2.txt": "Eli: The build servers cost more this month.\n",
    "finance/secret/2026-02-03 f3.txt": "Fay: Salary bands for next year are draft only.\n",
    "finance/wait/2026-02-04 f4.txt": "Gus: The audit date is not fixed yet.\n",
}
F1, F2, F3, F4 = (
    "2026-02-01-f1",
    "2026-02-02-f2",
    "2026-02-03-f3",
    "2026-02-04-f4",
)


def _write_config(
    tmp_path: Path, rules: list[str], collections: tuple[str, ...] = ("eng", "finance")
) -> None:
    lines = ["sources:", "  team:", "    type: folder", "    path: meetings", "collections:"]
    lines += [f"  {name}: {{}}" for name in collections]
    lines += ["routing:", "  rules:"] + [f"    - {rule}" for rule in rules]
    (tmp_path / "mnv.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_files(tmp_path: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        target = tmp_path / "meetings" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def _project(tmp_path: Path, monkeypatch, files: dict[str, str]) -> None:
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, BASE_RULES)
    _write_files(tmp_path, files)


def _run(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _sync(capsys) -> None:
    code, _, err = _run(capsys, "sync")
    assert (code, err) == (0, [])


def _sync_and_build(capsys) -> None:
    _sync(capsys)
    code, _, err = _run(capsys, "build")
    assert (code, err) == (0, [])


def _store(tmp_path: Path, collection: str) -> Path:
    return tmp_path / "index" / collection / "layers.duckdb"


def _ids(path: Path) -> dict[str, set[str]]:
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        return {
            table: {row[0] for row in conn.execute(f"SELECT meeting_id FROM {table}").fetchall()}
            for table in STORE_TABLES
        }


def _digests(path: Path) -> dict[str, str]:
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        return dict(conn.execute("SELECT meeting_id, source_sha256 FROM meetings").fetchall())


def _file_state(path: Path) -> tuple[bytes, int]:
    return path.read_bytes(), path.stat().st_mtime_ns


def _manifest_rows(tmp_path: Path, sql: str) -> list[tuple]:
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def _routing(tmp_path: Path) -> dict[str, tuple]:
    rows = _manifest_rows(tmp_path, "SELECT meeting_id, decision, collection FROM routing")
    return {row[0]: row[1:] for row in rows}


def test_build_one_collection_removes_moved_held_and_excluded_meetings_elsewhere(
    tmp_path, monkeypatch, capsys
):
    """Resolution 1 and COL-003: `--collection eng` still clears finance of meetings that
    are moved, excluded or held, without embedding anything into finance."""
    _project(tmp_path, monkeypatch, {**ENG, **FINANCE})
    _sync_and_build(capsys)
    finance = _store(tmp_path, "finance")
    assert _ids(finance) == {table: {F1, F2, F3, F4} for table in STORE_TABLES}

    _write_config(
        tmp_path,
        [
            '{folder: "finance/move/", collection: eng}',
            '{folder: "finance/secret/", exclude: true}',
            '{folder: "finance/wait/", hold: true}',
            *BASE_RULES,
        ],
    )
    code, out, err = _run(capsys, "build", "--collection", "eng")

    assert (code, err) == (0, [])
    assert F2 in _ids(_store(tmp_path, "eng"))["meetings"]
    assert _ids(finance) == {table: {F1} for table in STORE_TABLES}
    for meeting_id in (F2, F3, F4):
        assert f"{meeting_id}: removed" in out
    assert f"{F1}: unchanged" not in out
    assert "saved: index/finance/layers.duckdb" in out
    routing = _routing(tmp_path)
    assert routing[F2] == ("collection", "eng")
    assert routing[F3] == ("exclude", None)
    assert routing[F4] == ("hold", None)
    assert not (finance.parent / "layers.duckdb.tmp").exists()


def test_build_one_collection_adds_nothing_elsewhere(tmp_path, monkeypatch, capsys):
    """D-17: outside `--collection` a new meeting is not added and a changed one keeps its
    old rows; a store with nothing to remove is not rewritten."""
    first = "finance/2026-02-01 f1.txt"
    _project(tmp_path, monkeypatch, {**ENG, first: FINANCE[first]})
    _sync_and_build(capsys)
    finance = _store(tmp_path, "finance")
    before = _file_state(finance)
    old_digest = _digests(finance)[F1]

    _write_files(
        tmp_path,
        {
            "finance/2026-02-05 new.txt": "Hal: The new vendor invoice arrived.\n",
            first: "Dana: The quarterly budget is now over plan.\n",
        },
    )
    _sync(capsys)
    code, out, err = _run(capsys, "build", "--collection", "eng")

    assert (code, err) == (0, [])
    assert out == ["2026-01-05-eng-standup: unchanged"]
    assert _file_state(finance) == before
    assert _digests(finance) == {F1: old_digest}
    assert _routing(tmp_path)["2026-02-05-new"] == ("collection", "finance")


def test_build_unknown_collection_is_one_error_line(tmp_path, monkeypatch, capsys):
    """D-17: an unknown `--collection` is one error line and creates nothing."""
    _project(tmp_path, monkeypatch, ENG)

    code, out, err = _run(capsys, "build", "--collection", "nope")

    assert (code, out, err) == (1, [], ["mnv: error: unknown collection nope"])
    assert not (tmp_path / "index").exists()
    if (tmp_path / ".mnv" / "manifest.sqlite").exists():
        assert _manifest_rows(tmp_path, "SELECT * FROM routing") == []
