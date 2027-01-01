"""`mnv build` across its lifecycle: one collection, failures, removals and stray folders.

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
(COL-003, COL-006) and openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md
(STO-002). Phase 39 context: D-16, D-17, D-18 and resolution 1. Resolution 8 (no store for a
collection with no meetings) is replaced by ticket 100, option A: such a collection gets an
empty store.

Stores are read only inside `closing(...)` and closed before the next `main` call: DuckDB
keeps one instance per path in a process, so an open connection would hide the swapped
file (39-RESEARCH Pitfall 1).
"""

import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import duckdb
import httpx
import pytest

import mnv.build
from mnv.cli import main
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.store import StoreError, ingest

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


def _term_items(path: Path, meeting_ids: set[str]) -> tuple[set[tuple], set[tuple]]:
    """(term_docs items of these meetings, every item that still has a terms row)."""
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        docs = {
            (item_type, item_id)
            for item_type, item_id, meeting_id in conn.execute(
                "SELECT item_type, item_id, meeting_id FROM term_docs"
            ).fetchall()
            if meeting_id in meeting_ids
        }
        terms = set(conn.execute("SELECT DISTINCT item_type, item_id FROM terms").fetchall())
    return docs, terms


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


def _routing_rows(tmp_path: Path) -> list[tuple]:
    return _manifest_rows(tmp_path, "SELECT * FROM routing ORDER BY meeting_id")


def _temp_files(store: Path) -> list[Path]:
    names = ("layers.duckdb.tmp", "layers.duckdb.tmp.wal")
    return [store.with_name(name) for name in names if store.with_name(name).exists()]


def test_build_one_collection_removes_moved_held_and_excluded_meetings_elsewhere(
    tmp_path, monkeypatch, capsys
):
    """Resolution 1 and COL-003: `--collection eng` still clears finance of meetings that
    are moved, excluded or held, without embedding anything into finance."""
    _project(tmp_path, monkeypatch, {**ENG, **FINANCE})
    _sync_and_build(capsys)
    finance = _store(tmp_path, "finance")
    assert _ids(finance) == {table: {F1, F2, F3, F4} for table in STORE_TABLES}
    gone_items, terms = _term_items(finance, {F2, F3, F4})
    kept_items, _ = _term_items(finance, {F1})
    # The items have terms rows before the build, so the checks below bite.
    assert gone_items and gone_items <= terms
    assert kept_items and kept_items <= terms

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
    # terms has no meeting id: the removed meetings' items must have left it too.
    _, terms = _term_items(finance, set())
    assert not gone_items & terms
    assert kept_items <= terms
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

    assert (code, out, err) == (1, [], ["mnv: error: unknown collection nope. Choose a collection listed in mnv.yaml."])
    assert not (tmp_path / "index").exists()
    if (tmp_path / ".mnv" / "manifest.sqlite").exists():
        assert _manifest_rows(tmp_path, "SELECT * FROM routing") == []


STANDUP = "2026-01-05-eng-standup"
RETRO = ("eng/2026-01-12 eng retro.txt", "Chen: We need better staging data.\n")
PLANNING = ("eng/2026-01-19 eng planning.txt", "Ivan: The next sprint starts on Monday.\n")


def test_refused_replacement_keeps_indexed_meeting(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("mnv.routing.now_utc", lambda: "2026-01-01T00:00:00+00:00")
    _project(tmp_path, monkeypatch, ENG)
    monkeypatch.setenv("MNV_LIMITS__MAX_FILE_MB", "1")
    _sync_and_build(capsys)
    routing_before = _routing_rows(tmp_path)
    _write_files(tmp_path, {next(iter(ENG)): "x" * (2 * 1024**2)})

    code, _, err = _run(capsys, "sync")
    assert code == 0
    assert len(err) == 1 and "limits.max_file_mb" in err[0]
    assert _manifest_rows(tmp_path, "SELECT status FROM files") == [("refused",)]

    code, out, err = _run(capsys, "build")
    assert (code, err) == (0, [])
    assert f"{STANDUP}: unchanged" in out
    assert _ids(_store(tmp_path, "eng")) == {table: {STANDUP} for table in STORE_TABLES}
    assert _routing_rows(tmp_path) == routing_before


@pytest.mark.parametrize("damage", [b"\xc3\x28", None], ids=["invalid-utf8", "deleted"])
def test_unreadable_cache_keeps_rows_and_exits_1(tmp_path, monkeypatch, capsys, damage):
    """T-39-16: a cache copy that cannot be read or parsed keeps its rows and its routing
    row; the rest of the build is still written and the exit code is 1."""
    _project(tmp_path, monkeypatch, ENG)
    _sync_and_build(capsys)
    eng = _store(tmp_path, "eng")
    _write_files(tmp_path, dict([RETRO]))
    _sync(capsys)
    ((cache_path,),) = _manifest_rows(
        tmp_path, f"SELECT cache_path FROM files WHERE meeting_id = '{STANDUP}'"
    )
    cache = tmp_path / ".mnv" / cache_path
    if damage is None:
        cache.unlink()
    else:
        cache.write_bytes(damage)
    routing_before = [row for row in _routing_rows(tmp_path) if row[0] == STANDUP]
    assert routing_before

    code, out, err = _run(capsys, "build")

    assert code == 1
    (line,) = err
    assert line.startswith(f"mnv: error: cannot read {STANDUP}")
    assert f"{STANDUP}: unchanged" in out
    assert "saved: index/eng/layers.duckdb" in out
    assert _ids(eng) == {table: {STANDUP, "2026-01-12-eng-retro"} for table in STORE_TABLES}
    assert [row for row in _routing_rows(tmp_path) if row[0] == STANDUP] == routing_before


def _break_cache(tmp_path: Path, meeting_id: str, damage: bytes | None) -> None:
    ((cache_path,),) = _manifest_rows(
        tmp_path, f"SELECT cache_path FROM files WHERE meeting_id = '{meeting_id}'"
    )
    cache = tmp_path / ".mnv" / cache_path
    if damage is None:
        cache.unlink()
    else:
        cache.write_bytes(damage)


@pytest.mark.parametrize("build_args", [(), ("--collection", "finance")], ids=["all", "other"])
@pytest.mark.parametrize("damage", [b"\xc3\x28", None], ids=["invalid-utf8", "deleted"])
def test_person_exclusion_of_unreadable_file_removes_its_rows(
    tmp_path, monkeypatch, capsys, damage, build_args
):
    """COL-003 (WR-03): a person's exclusion needs no file content, so it applies to a
    meeting whose cache copy cannot be read, on every build and outside `--collection`."""
    first = "finance/2026-02-01 f1.txt"
    _project(tmp_path, monkeypatch, {**ENG, first: FINANCE[first]})
    _sync_and_build(capsys)
    eng = _store(tmp_path, "eng")
    _break_cache(tmp_path, STANDUP, damage)
    code, out, err = _run(capsys, "review", STANDUP, "--exclude")
    assert (code, out, err) == (0, [f"{STANDUP}\texcluded\tperson"], [])

    outs = []
    for _ in range(2):
        code, out, err = _run(capsys, "build", *build_args)
        outs.append(out)

        assert code == 1
        (line,) = err
        assert line.startswith(f"mnv: error: cannot read {STANDUP}")
        assert _ids(eng) == {table: set() for table in STORE_TABLES}
        assert _ids(_store(tmp_path, "finance")) == {table: {F1} for table in STORE_TABLES}
        assert _routing(tmp_path)[STANDUP] == ("exclude", None)
    # The first build removed the rows; the second had nothing left to remove.
    assert f"{STANDUP}: removed" in outs[0]
    assert f"{STANDUP}: removed" not in outs[1]


def test_person_move_of_unreadable_file_leaves_other_stores(tmp_path, monkeypatch, capsys):
    """COL-006 (WR-03): a person decision to another collection removes an unreadable
    meeting from its old store; without readable content it is not added to the new one."""
    first = "finance/2026-02-01 f1.txt"
    _project(tmp_path, monkeypatch, {**ENG, first: FINANCE[first]})
    _sync_and_build(capsys)
    _break_cache(tmp_path, STANDUP, b"\xc3\x28")
    code, _, err = _run(capsys, "review", STANDUP, "--collection", "finance")
    assert (code, err) == (0, [])

    code, out, err = _run(capsys, "build")

    assert code == 1
    (line,) = err
    assert line.startswith(f"mnv: error: cannot read {STANDUP}")
    assert f"{STANDUP}: removed" in out
    assert _ids(_store(tmp_path, "eng")) == {table: set() for table in STORE_TABLES}
    assert _ids(_store(tmp_path, "finance")) == {table: {F1} for table in STORE_TABLES}
    assert _routing(tmp_path)[STANDUP] == ("collection", "finance")


def test_person_decision_for_removed_collection_removes_unreadable_rows(
    tmp_path, monkeypatch, capsys
):
    """COL-003 (WR-03): a person decision that names a collection no longer configured is a
    hold, and a hold needs no file content: the unreadable meeting leaves every store."""
    first = "finance/2026-02-01 f1.txt"
    _project(tmp_path, monkeypatch, {**ENG, first: FINANCE[first]})
    _sync_and_build(capsys)
    finance_before = _ids(_store(tmp_path, "finance"))
    code, _, err = _run(capsys, "review", STANDUP, "--collection", "finance")
    assert (code, err) == (0, [])
    _break_cache(tmp_path, STANDUP, b"\xc3\x28")
    _write_config(tmp_path, [BASE_RULES[0]], collections=("eng",))

    code, out, err = _run(capsys, "build")

    assert code == 1
    assert any(line.startswith(f"mnv: error: cannot read {STANDUP}") for line in err)
    assert f"{STANDUP}: removed" in out
    assert _ids(_store(tmp_path, "eng")) == {table: set() for table in STORE_TABLES}
    # The finance folder is no configured collection now: it is ignored, not changed.
    assert _ids(_store(tmp_path, "finance")) == finance_before
    # WR-05: the hold is stored, so `mnv review` and `mnv route --dry-run` show it.
    assert _routing(tmp_path)[STANDUP] == ("hold", None)
    # The held count includes it next to the finance meeting no rule routes now.
    assert "held: 2" in out
    code, out, _ = _run(capsys, "review")
    assert code == 0
    reason = "person decision names unknown collection finance"
    assert any(line.startswith(f"{STANDUP}\t") and reason in line for line in out), out
    code, out, _ = _run(capsys, "route", "--dry-run")
    assert code == 1
    assert any(line.startswith(f"{STANDUP}\theld") for line in out), out


def test_embedder_mismatch_changes_nothing_and_loads_no_model(
    tmp_path, monkeypatch, capsys, offline_network
):
    """STO-002 through COL-006: a hash store and the model2vec embedder stop the build
    before routing, any store change or any model load."""
    first = "finance/2026-02-01 f1.txt"
    _project(tmp_path, monkeypatch, {**ENG, first: FINANCE[first]})
    _sync_and_build(capsys)
    # A pending change: routing would add a row for it if the build got that far.
    _write_files(tmp_path, dict([RETRO]))
    _sync(capsys)
    routing_before = _routing_rows(tmp_path)
    stores_before = {name: _store(tmp_path, name).read_bytes() for name in ("eng", "finance")}

    def unexpected_model_load(*args, **kwargs):
        raise AssertionError("mnv build constructed a model2vec model")

    monkeypatch.setattr(Model2VecEmbedder, "__init__", unexpected_model_load)
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")

    code, out, err = _run(capsys, "build")

    assert (code, out) == (1, [])
    (line,) = err
    assert HashEmbedder.name in line
    assert Model2VecEmbedder.name in line
    assert "run mnv rebuild --collection " in line
    assert _routing_rows(tmp_path) == routing_before
    assert {
        name: _store(tmp_path, name).read_bytes() for name in ("eng", "finance")
    } == stores_before


def test_failed_write_leaves_store_and_no_temp_files(tmp_path, monkeypatch, capsys):
    """D-16 and design D2: a failure inside the copy leaves the live store as it was."""
    _project(tmp_path, monkeypatch, ENG)
    _sync_and_build(capsys)
    eng = _store(tmp_path, "eng")
    _write_files(tmp_path, dict([RETRO, PLANNING]))
    _sync(capsys)
    before = eng.read_bytes()
    real_insert = mnv.build.insert_meeting
    calls = []

    def failing_insert(*args, **kwargs):
        calls.append(args[1])
        if len(calls) == 2:
            raise StoreError("injected failure")
        return real_insert(*args, **kwargs)

    monkeypatch.setattr(mnv.build, "insert_meeting", failing_insert)

    code, _, err = _run(capsys, "build")

    assert (code, err) == (1, ["mnv: error: injected failure. Check the meeting and configuration."])
    assert len(calls) == 2
    assert eng.read_bytes() == before
    assert _temp_files(eng) == []


def test_failed_store_write_still_applies_removals_everywhere(tmp_path, monkeypatch, capsys):
    """COL-003 and COL-006 (WR-02): a store write that fails on an insert does not stop
    the other collections. Excluded meetings leave the failing store through a
    removal-only rewrite and leave the later store too; every error is printed."""
    _project(tmp_path, monkeypatch, {**ENG, **FINANCE})
    _sync_and_build(capsys)
    eng, finance = _store(tmp_path, "eng"), _store(tmp_path, "finance")
    for meeting_id in (STANDUP, F3):
        code, _, err = _run(capsys, "review", meeting_id, "--exclude")
        assert (code, err) == (0, [])
    _write_files(tmp_path, dict([RETRO]))
    _sync(capsys)
    _break_cache(tmp_path, F4, b"\xc3\x28")
    real_insert = mnv.build.insert_meeting

    def failing_insert(*args, **kwargs):
        if args[1] == "2026-01-12-eng-retro":
            raise StoreError("injected failure")
        return real_insert(*args, **kwargs)

    monkeypatch.setattr(mnv.build, "insert_meeting", failing_insert)

    code, out, err = _run(capsys, "build")

    assert code == 1
    assert "mnv: error: injected failure. Check the meeting and configuration." in err
    assert any(line.startswith(f"mnv: error: cannot read {F4}") for line in err)
    assert len(err) == 2
    # The failing collection: the excluded meeting is gone, the failed insert never landed.
    assert _ids(eng) == {table: set() for table in STORE_TABLES}
    assert f"{STANDUP}: removed" in out
    assert "saved: index/eng/layers.duckdb" in out
    # The later collection is still written; the unreadable meeting keeps its rows.
    assert _ids(finance) == {table: {F1, F2, F4} for table in STORE_TABLES}
    assert f"{F3}: removed" in out
    assert "saved: index/finance/layers.duckdb" in out
    assert _temp_files(eng) == [] and _temp_files(finance) == []


def test_failed_removal_retry_is_recorded_and_the_build_goes_on(tmp_path, monkeypatch, capsys):
    """WR-02: when the removal-only rewrite of a failed store fails too, both errors are
    printed, the store stays as it was, and later collections are still written."""
    _project(tmp_path, monkeypatch, {**ENG, **FINANCE})
    _sync_and_build(capsys)
    eng, finance = _store(tmp_path, "eng"), _store(tmp_path, "finance")
    before = eng.read_bytes()
    for meeting_id in (STANDUP, F3):
        code, _, err = _run(capsys, "review", meeting_id, "--exclude")
        assert (code, err) == (0, [])
    real_delete = mnv.build.delete_meeting

    def failing_delete(conn, meeting_id):
        if meeting_id == STANDUP:
            raise StoreError("injected failure")
        return real_delete(conn, meeting_id)

    monkeypatch.setattr(mnv.build, "delete_meeting", failing_delete)

    code, out, err = _run(capsys, "build")

    assert code == 1
    assert err == [
        "mnv: error: injected failure. Check the meeting and configuration.",
        "mnv: error: cannot remove meetings from index/eng/layers.duckdb: injected failure. Check the meeting and configuration.",
    ]
    assert eng.read_bytes() == before
    assert _temp_files(eng) == []
    assert _ids(finance) == {table: {F1, F2, F4} for table in STORE_TABLES}
    assert "saved: index/finance/layers.duckdb" in out


STALE_WRITER = """
import os
import sys

import duckdb

conn = duckdb.connect(sys.argv[1])
conn.execute("CREATE TABLE stale_marker (value INTEGER)")
conn.execute("INSERT INTO stale_marker VALUES (99)")
os._exit(0)
"""


def test_stale_temp_wal_is_not_replayed(tmp_path, monkeypatch, capsys):
    """Pitfall 2: a WAL left beside `layers.duckdb.tmp` by a killed build never reaches
    the next build's copy."""
    _project(tmp_path, monkeypatch, ENG)
    _sync_and_build(capsys)
    eng = _store(tmp_path, "eng")
    tmp = eng.with_name("layers.duckdb.tmp")
    tmp.write_bytes(eng.read_bytes())
    subprocess.run([sys.executable, "-c", STALE_WRITER, str(tmp)], check=True, timeout=60)
    assert eng.with_name("layers.duckdb.tmp.wal").exists()
    _write_files(tmp_path, dict([RETRO]))
    _sync(capsys)

    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert "saved: index/eng/layers.duckdb" in out
    with closing(duckdb.connect(str(eng), read_only=True)) as conn:
        tables = {
            row[0] for row in conn.execute("SELECT table_name FROM duckdb_tables()").fetchall()
        }
        meetings = {row[0] for row in conn.execute("SELECT meeting_id FROM meetings").fetchall()}
    assert "stale_marker" not in tables
    assert meetings == {STANDUP, "2026-01-12-eng-retro"}
    assert _temp_files(eng) == []


def test_build_requires_embed_role(tmp_path, monkeypatch, capsys):
    """A build needs an embedder: the embed role off and no `MNV_EMBEDDER` is one error."""
    _project(tmp_path, monkeypatch, ENG)
    with (tmp_path / "mnv.yaml").open("a", encoding="utf-8") as config:
        config.write("models: {embed: off}\n")
    monkeypatch.delenv("MNV_EMBEDDER")

    code, out, err = _run(capsys, "build")

    assert (code, out, err) == (1, [], ["mnv: error: build requires the embed role, which is off. Check mnv.yaml and retry."])
    assert not (tmp_path / "index").exists()


def test_removed_source_file_leaves_the_store(tmp_path, monkeypatch, capsys):
    """COL-006: a meeting whose source file was removed leaves its store and its routing
    row on the next build."""
    _project(tmp_path, monkeypatch, {**ENG, **FINANCE})
    _sync_and_build(capsys)
    (tmp_path / "meetings" / "finance" / "2026-02-01 f1.txt").unlink()
    _sync(capsys)
    assert _manifest_rows(tmp_path, f"SELECT status FROM files WHERE meeting_id = '{F1}'") == [
        ("removed",)
    ]

    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert f"{F1}: removed" in out
    assert _ids(_store(tmp_path, "finance")) == {table: {F2, F3, F4} for table in STORE_TABLES}
    assert F1 not in _routing(tmp_path)


def test_collection_without_meetings_gets_an_empty_store(tmp_path, monkeypatch, capsys):
    """Ticket 100, option A: a configured collection that no meeting is routed to gets an
    empty store, so `mnv find` and `mnv show` can treat a missing store as an error."""
    _project(tmp_path, monkeypatch, ENG)
    _write_config(tmp_path, BASE_RULES, collections=("archive", "eng", "finance"))
    _sync(capsys)

    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    archive = _store(tmp_path, "archive")
    assert out[:2] == ["archive: no meetings", f"saved: {Path('index/archive/layers.duckdb')}"]
    assert _ids(archive) == {table: set() for table in STORE_TABLES}
    before = _file_state(archive)

    # D-16: the empty store that is already there is not written again.
    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert out[0] == "archive: no meetings"
    assert not any("archive/layers.duckdb" in line for line in out)
    assert _file_state(archive) == before


def _store_embedder(path: Path) -> str:
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        (name,) = conn.execute("SELECT value FROM store_info WHERE key = 'embedder'").fetchone()
    return name


def test_empty_store_loads_no_local_model(tmp_path, monkeypatch, capsys, offline_network):
    """Option A (40-REVIEW iteration 3 WR-02): a local identity is written without a model."""

    def unexpected_model_load(*args, **kwargs):
        raise AssertionError("mnv build constructed a model2vec model")

    monkeypatch.setattr(Model2VecEmbedder, "__init__", unexpected_model_load)
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    _project(tmp_path, monkeypatch, {})
    _write_config(tmp_path, ['{folder: "archive/", collection: archive}'], ("archive",))
    (tmp_path / "meetings").mkdir()
    _sync(capsys)

    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert out == ["archive: no meetings", "saved: index/archive/layers.duckdb"]
    archive = _store(tmp_path, "archive")
    assert _ids(archive) == {table: set() for table in STORE_TABLES}
    assert _store_embedder(archive) == Model2VecEmbedder.name


def _remote_project(tmp_path, monkeypatch, openai_transport, *replies):
    monkeypatch.delenv("MNV_EMBEDDER")
    fake = openai_transport(*replies)
    client = httpx.Client

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)
    _project(tmp_path, monkeypatch, {})
    (tmp_path / "meetings").mkdir()
    (tmp_path / "mnv.yaml").write_text(
        "sources:\n  team:\n    type: folder\n    path: meetings\n"
        "collections:\n  archive: {}\n"
        "models:\n  embed:\n    type: openai\n"
        "    base_url: https://embed.example.test/v1\n    model: synthetic:small\n",
        encoding="utf-8",
    )
    return fake


def _probe_reply(request: httpx.Request) -> httpx.Response:
    inputs = json.loads(request.content)["input"]
    return httpx.Response(200, json={"data": [
        {"index": index, "embedding": [1.0, 0.5, 0.25]} for index, _ in enumerate(inputs)
    ]})


def test_empty_store_with_remote_embedder_probes_once(
    tmp_path, monkeypatch, capsys, openai_transport
):
    """Option A (WR-02): a remote identity needs one dimension probe; D-16 then sends none."""
    fake = _remote_project(tmp_path, monkeypatch, openai_transport, _probe_reply)
    _sync(capsys)

    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert out == ["archive: no meetings", "saved: index/archive/layers.duckdb"]
    assert [request["body"]["input"] for request in fake.requests] == [["dimension probe"]]
    assert _ids(_store(tmp_path, "archive")) == {table: set() for table in STORE_TABLES}

    # The scripted provider has no reply left, so any request would fail the build.
    code, out, err = _run(capsys, "build")

    assert (code, err, out) == (0, [], ["archive: no meetings"])
    assert len(fake.requests) == 1


def test_failed_empty_store_write_adds_no_line(tmp_path, monkeypatch, capsys, openai_transport):
    """Option A (40-REVIEW iteration 3 WR-01): a failed write adds an error and no line."""
    fake = _remote_project(
        tmp_path, monkeypatch, openai_transport, httpx.Response(401, json={"error": {}})
    )
    _sync(capsys)

    code, out, err = _run(capsys, "build")

    assert code == 1
    assert out == []
    assert len(err) == 1
    assert len(fake.requests) == 1
    assert not _store(tmp_path, "archive").exists()


def test_unconfigured_folder_is_warned_once_and_left_alone(tmp_path, monkeypatch, capsys):
    """D-18: a folder under `index_dir` that is no configured collection gets one warning
    and is not touched; dot folders and files in `index_dir` get none."""
    _project(tmp_path, monkeypatch, {**ENG, "old/2026-03-01 old sync.txt": "Jo: Old notes.\n"})
    _write_config(
        tmp_path, [*BASE_RULES, '{folder: "old/", collection: old}'], ("eng", "finance", "old")
    )
    _sync_and_build(capsys)
    single = tmp_path / "single" / "2026-03-02 single.txt"
    single.parent.mkdir()
    single.write_text("Kim: One meeting for mnv ingest.\n", encoding="utf-8")
    ingest(single, tmp_path / "index", "hash")
    (tmp_path / "index" / ".layers-tmp").mkdir(exist_ok=True)
    kept = [_store(tmp_path, "old"), tmp_path / "index" / "layers.duckdb"]
    before = [_file_state(path) for path in kept]
    _write_config(tmp_path, BASE_RULES)

    code, _, err = _run(capsys, "build")

    assert (code, err) == (0, ["mnv: warning: index/old is not a configured collection; ignored"])
    assert [_file_state(path) for path in kept] == before


def test_build_without_collections_is_an_error(tmp_path, monkeypatch, capsys):
    """A build with no `collections` is one error line and creates nothing."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        "sources:\n  team:\n    type: folder\n    path: meetings\n", encoding="utf-8"
    )

    code, out, err = _run(capsys, "build")

    assert (code, out, err) == (1, [], ["mnv: error: no collections configured. Check mnv.yaml and retry."])
    assert not (tmp_path / "index").exists()

def test_build_missing_extra_retry(tmp_path, monkeypatch, capsys):
    from mnv import local_translation

    source = "La próxima reunión será el lunes por la mañana"
    _project(tmp_path, monkeypatch, {f"{name}/team-{name}.txt": f"Ada: {source}" for name in ("eng", "finance")})
    _sync(capsys)

    def missing():
        raise local_translation.MissingExtra("uv sync --extra translate")

    monkeypatch.setattr(local_translation, "check_runtime", missing)
    config = Path("mnv.yaml")
    original = config.read_text()
    config.write_text(original + "language: {mode: english}\n")
    code, _, err = _run(capsys, "build")
    assert code == 1 and "uv sync --extra translate" in err[0]
    config.write_text(original)
    code, _, err = _run(capsys, "build")
    assert code == 0 and len(err) == 1 and "2 utterances" in err[0] and "uv sync --extra translate" in err[0]
    for name in ("eng", "finance"):
        with closing(duckdb.connect(str(_store(tmp_path, name)))) as conn:
            assert conn.execute("SELECT text FROM utterances").fetchone() == (source,)
            assert conn.execute("SELECT count(*) FROM store_info WHERE key LIKE 'translation_failed:%'").fetchone() == (1,)
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: "The next meeting is on Monday morning")
    assert _run(capsys, "build")[0] == 0
    for name in ("eng", "finance"):
        with closing(duckdb.connect(str(_store(tmp_path, name)))) as conn:
            assert conn.execute("SELECT text FROM utterances").fetchone() == ("The next meeting is on Monday morning",)
            assert conn.execute("SELECT count(*) FROM store_info WHERE key LIKE 'translation_failed:%'").fetchone() == (0,)

def test_mixed_collection_modes(tmp_path, monkeypatch, capsys):
    from mnv import local_translation, store

    _project(tmp_path, monkeypatch, ENG | FINANCE)
    config = Path("mnv.yaml")
    config.write_text(config.read_text() + "language: {mode: multilingual}\n")
    _sync_and_build(capsys)
    with closing(duckdb.connect(str(_store(tmp_path, "eng")))) as conn:
        conn.execute("DELETE FROM store_info WHERE key='language.mode'")
    rules = BASE_RULES + ['{folder: "new/", collection: new}', '{folder: "later/", collection: later}']
    _write_config(tmp_path, rules[:3], ("eng", "finance", "new", "empty"))
    _sync_and_build(capsys)
    _write_config(tmp_path, rules, ("eng", "finance", "new", "empty", "later"))
    source = "La próxima reunión será el lunes por la mañana"
    translated = "The next meeting is on Monday morning"
    names = ("eng", "finance", "new", "later")
    _write_files(tmp_path, {f"{name}/next-{name}.txt": f"Ada: {source} {name}" for name in names})
    calls = []
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: calls.append(text) or translated)
    _sync_and_build(capsys)
    assert sorted(calls) == [f"{source} later", f"{source} new"]
    assert _run(capsys, "build")[0] == 0
    assert len(calls) == 2
    for name in (*names, "empty"):
        with closing(duckdb.connect(str(_store(tmp_path, name)))) as conn:
            english = name not in ("eng", "finance")
            assert store.check_mode(conn, None) == ("english" if english else "multilingual")
            if name != "empty":
                text = conn.execute("SELECT text FROM utterances WHERE meeting_id = ?", [f"next-{name}"]).fetchone()
                assert text == (translated if english else f"{source} {name}",)


def test_build_mode_preflight(tmp_path, monkeypatch, capsys):
    from mnv import local_translation

    _project(tmp_path, monkeypatch, ENG | FINANCE)
    config = Path("mnv.yaml")
    original = config.read_text()
    config.write_text(original + "language: {mode: multilingual}\n")
    _sync(capsys)
    assert _run(capsys, "build", "--collection", "finance")[0] == 0
    config.write_text(original + "language: {mode: english}\n")
    _write_files(tmp_path, {"eng/spanish.txt": "Ada: La próxima reunión será el lunes por la mañana"})
    _sync(capsys)
    before = _file_state(_store(tmp_path, "finance"))
    monkeypatch.setattr(local_translation, "load_model", lambda: pytest.fail("unexpected translation"))
    code, _, err = _run(capsys, "build")
    assert code == 1 and len(err) == 1
    assert all(word in err[0] for word in ("multilingual", "english", "mnv rebuild --collection finance"))
    assert _file_state(_store(tmp_path, "finance")) == before
    assert not _store(tmp_path, "eng").exists()

def test_build_selected_collection_mode(tmp_path, monkeypatch, capsys):
    from mnv import store

    _project(tmp_path, monkeypatch, ENG | FINANCE)
    config = Path("mnv.yaml")
    original = config.read_text()
    config.write_text(original + "language: {mode: multilingual}\n")
    _sync_and_build(capsys)
    config.write_text(original)
    _write_config(tmp_path, [BASE_RULES[0], '{folder: "finance/", collection: eng}'])
    assert _run(capsys, "build", "--collection", "eng")[0] == 0
    with closing(duckdb.connect(str(_store(tmp_path, "finance")))) as conn:
        assert store.check_mode(conn, None) == "multilingual"
        assert conn.execute("SELECT count(*) FROM meetings").fetchone() == (0,)
