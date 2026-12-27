"""`mnv route` and `mnv review` (COL-001, COL-003, COL-006, D-01 to D-03).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md

Stores are read only inside `closing(...)` and closed before the next `main` call: DuckDB
keeps one instance per path in a process, so an open connection would hide the swapped
file (39-RESEARCH Pitfall 1).
"""

import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import duckdb
import pytest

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


HELD = "2026-11-03-standup"
HELD_FILES = {
    "eng": {
        "2026-01-05 standup.txt": "Anna: The deploy pipeline is green again.\n",
        "2026-01-12 retro.txt": "Anna: The release slipped by two days.\n",
    },
    "finance": {"2026-01-07 budget.txt": "Dana: The quarterly budget is under plan.\n"},
    "other": {"2026-11-03-standup.txt": "Gus: The printer on floor two is fixed.\n"},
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


def _person_decisions(tmp_path: Path) -> dict[str, str | None]:
    with closing(_manifest(tmp_path)) as conn:
        return dict(conn.execute("SELECT meeting_id, collection FROM person_decisions"))


def test_review_lists_held_files_with_id_first(tmp_path, monkeypatch, capsys):
    """D-01, D-03, COL-003: one line per held file, meeting id first, then the COL-003 fields."""
    files = {**HELD_FILES, "other": {**HELD_FILES["other"], "offsite notes.txt": "Fay: Booked.\n"}}
    _project(tmp_path, monkeypatch, files)
    _ok(capsys, "sync")
    assert _ok(capsys, "review") == ["nothing to review"]
    _ok(capsys, "route")

    out = _ok(capsys, "review")

    assert out == [
        f"{HELD}\tteam\t2026-11-03-standup.txt\t2026-11-03\tno rule matched\t-",
        "offsite-notes\tteam\toffsite notes.txt\tno date\tno rule matched\t-",
    ]


def test_review_lines_clean_fields_and_format_scores(tmp_path, monkeypatch, capsys):
    """T-39-19: a name cannot split a line; scores print as sorted name=score pairs."""
    name = "2026-11-04 a b c.txt"
    _project(tmp_path, monkeypatch, {"other": {name: "Gus: Hello there.\n"}})
    _ok(capsys, "sync")
    _ok(capsys, "route")
    with closing(_manifest(tmp_path)) as conn:
        conn.execute("UPDATE routing SET scores = ?", ('{"finance": 0.4, "eng": 0.25}',))
        conn.commit()

    out = _ok(capsys, "review")

    fields = ["2026-11-04-a-b-c", "team", "2026-11-04 a b c.txt", "2026-11-04", "no rule matched"]
    assert out == ["\t".join([*fields, "eng=0.25 finance=0.40"])]


def test_person_decision_survives_change_sync_and_build(tmp_path, monkeypatch, capsys):
    """COL-003 "A person decides", ticket check 3: the decision wins on every later build."""
    _project(tmp_path, monkeypatch, HELD_FILES)
    _ok(capsys, "sync")
    _ok(capsys, "route")

    assert _ok(capsys, "review", HELD, "--collection", "finance") == [f"{HELD}\tfinance\tperson"]
    assert _ok(capsys, "review") == ["nothing to review"]
    _ok(capsys, "build")
    assert HELD in _ids(_store(tmp_path, "finance"))["meetings"]

    source = tmp_path / "meetings" / "other" / "2026-11-03-standup.txt"
    source.write_text("Gus: The printer on floor two broke again.\n", encoding="utf-8")
    config = (tmp_path / "mnv.yaml").read_text(encoding="utf-8")
    config = config.replace(
        "  rules:\n", '  rules:\n    - folder: "other/"\n      collection: eng\n'
    )
    (tmp_path / "mnv.yaml").write_text(config, encoding="utf-8")
    _ok(capsys, "sync")
    _ok(capsys, "build")

    new_sha = hashlib.sha256(source.read_bytes()).hexdigest()
    with closing(duckdb.connect(str(_store(tmp_path, "finance")), read_only=True)) as conn:
        stored = conn.execute(
            "SELECT source_sha256 FROM meetings WHERE meeting_id = ?", [HELD]
        ).fetchall()
    assert stored == [(new_sha,)]
    assert all(HELD not in ids for ids in _ids(_store(tmp_path, "eng")).values())
    assert _routing(tmp_path)[HELD] == ("collection", "finance", "person", None, "person")


def test_person_move_leaves_no_rows_in_old_store(tmp_path, monkeypatch, capsys):
    """COL-006 "A file moves", ticket check 6: a meeting built in eng moves to finance."""
    _project(tmp_path, monkeypatch, HELD_FILES)
    _ok(capsys, "sync")
    _ok(capsys, "build")
    assert A in _ids(_store(tmp_path, "eng"))["meetings"]
    items, terms = _term_items(_store(tmp_path, "eng"), {A})
    assert items and items <= terms

    assert _ok(capsys, "review", A, "--collection", "finance") == [f"{A}\tfinance\tperson"]
    _ok(capsys, "build")

    assert all(A in ids for ids in _ids(_store(tmp_path, "finance")).values())
    assert all(A not in ids for ids in _ids(_store(tmp_path, "eng")).values())
    _, eng_terms = _term_items(_store(tmp_path, "eng"), set())
    assert not items & eng_terms


def test_person_exclude_removes_meeting_and_route_shows_it(tmp_path, monkeypatch, capsys):
    """T-39-21: an excluded meeting leaves its store on the next build."""
    _project(tmp_path, monkeypatch, HELD_FILES)
    _ok(capsys, "sync")
    _ok(capsys, "build")

    assert _ok(capsys, "review", A, "--exclude") == [f"{A}\texcluded\tperson"]
    assert f"{A}\texcluded\tperson" in _ok(capsys, "route", "--dry-run")
    _ok(capsys, "build")

    stores = sorted((tmp_path / "index").glob("*/layers.duckdb"))
    assert stores
    for store in stores:
        assert all(A not in ids for ids in _ids(store).values())
    assert _person_decisions(tmp_path) == {A: None}


def test_review_errors_are_one_line(tmp_path, monkeypatch, capsys):
    """D-01, D-03, T-39-18: unknown id, unknown collection or removed meeting: one line, exit 1."""
    _project(tmp_path, monkeypatch)
    # Without a manifest: the collection is checked first, and no manifest is created.
    assert _run(capsys, "review", A, "--collection", "nope") == (
        1, [], ["mnv: error: unknown collection nope. Choose a collection listed in mnv.yaml."]
    )
    assert _run(capsys, "review", A, "--exclude") == (
        1, [], [f"mnv: error: unknown meeting id {A}. Check the meeting and configuration."]
    )
    assert not (tmp_path / ".mnv").exists()
    _ok(capsys, "sync")
    (tmp_path / "meetings" / "other" / "2026-01-09 offsite.txt").unlink()
    _ok(capsys, "sync")

    assert _run(capsys, "review", "nope", "--collection", "eng") == (
        1, [], ["mnv: error: unknown meeting id nope. Check the meeting and configuration."]
    )
    assert _run(capsys, "review", A, "--collection", "nope") == (
        1, [], ["mnv: error: unknown collection nope. Choose a collection listed in mnv.yaml."]
    )
    assert _run(capsys, "review", C, "--exclude") == (
        1, [], [f"mnv: error: meeting {C} is removed. Check the meeting and configuration."]
    )
    assert _person_decisions(tmp_path) == {}


def test_review_usage_errors(tmp_path, monkeypatch, capsys):
    """D-03: a key needs one option, an option needs a key, and the options exclude each other."""
    _project(tmp_path, monkeypatch)
    _ok(capsys, "sync")
    for args in (
        ["review", A],
        ["review", "--exclude"],
        ["review", "--collection", "eng"],
        ["review", A, "--collection", "eng", "--exclude"],
    ):
        with pytest.raises(SystemExit) as exc:
            main(args)
        assert exc.value.code == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        (diagnostic,) = captured.err.splitlines()
        assert diagnostic.startswith("mnv: error: ")
        assert diagnostic.endswith(". Check mnv review --help.")
    assert _person_decisions(tmp_path) == {}


def test_person_decision_for_a_removed_collection_holds(tmp_path, monkeypatch, capsys):
    """Resolution 9: a person decision naming a dropped collection holds the file."""
    _project(tmp_path, monkeypatch)
    _ok(capsys, "sync")
    _ok(capsys, "review", C, "--collection", "finance")
    config = (tmp_path / "mnv.yaml").read_text(encoding="utf-8")
    config = config.replace("  finance: {}\n", "").replace(
        '    - folder: "finance/"\n      collection: finance\n', ""
    )
    (tmp_path / "mnv.yaml").write_text(config, encoding="utf-8")

    out = _ok(capsys, "route")

    assert f"{C}\theld\tperson decision names unknown collection finance" in out
    assert _routing(tmp_path)[C] == (
        "hold", None, "person", None, "person decision names unknown collection finance"
    )


def _downgrade_to_version_1(tmp_path: Path) -> None:
    """Turn the manifest into what the code before phase 39 wrote (schema version 1)."""
    with closing(_manifest(tmp_path)) as conn:
        for table in MANIFEST_TABLES[1:]:
            conn.execute(f"DROP TABLE {table}")
        conn.execute("ALTER TABLE files DROP COLUMN source_path")
        conn.execute("PRAGMA user_version = 1")
        conn.commit()


def test_dry_run_and_review_list_leave_a_version_1_manifest_unchanged(
    tmp_path, monkeypatch, capsys
):
    """COL-003, COL-001 "When routing runs": a dry run writes nothing, even on an old manifest.

    The first command of the new code on a version 1 manifest may be a dry run; it must
    not migrate the manifest. Listing held files only reads, so it does not migrate either.
    """
    _project(tmp_path, monkeypatch)
    _ok(capsys, "sync")
    _downgrade_to_version_1(tmp_path)
    manifest = tmp_path / ".mnv" / "manifest.sqlite"
    before = (manifest.read_bytes(), _listing(manifest.parent))
    files_before = sorted(path.name for path in manifest.parent.iterdir())

    dry = _ok(capsys, "route", "--dry-run")
    listing = _ok(capsys, "review")

    assert (manifest.read_bytes(), _listing(manifest.parent)) == before
    # Not even the SQLite -wal and -shm files are left behind in the data folder.
    assert sorted(path.name for path in manifest.parent.iterdir()) == files_before
    with closing(_manifest(tmp_path)) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    assert dry == [f"{A}\teng\trule 1", f"{B}\tfinance\trule 2", f"{C}\theld\tno rule matched"]
    assert listing == ["nothing to review"]
    assert not (tmp_path / "index").exists()

    # A real route migrates the manifest and prints the same decisions.
    assert _ok(capsys, "route") == dry
    with closing(_manifest(tmp_path)) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 2
