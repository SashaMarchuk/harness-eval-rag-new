"""`mnv build`: routing and one layer store per collection (COL-001, COL-006, STO-002).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
and openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md (STO-002).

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
RULES = """routing:
  rules:
    - folder: "eng/"
      collection: {first}
    - folder: "finance/"
      collection: {second}
"""
CONFIG = """sources:
  team:
    type: folder
    path: meetings
collections:
  eng:
    description: Engineering work.
  finance: {{}}
""" + RULES
ENG = {
    "2026-01-05 eng standup.txt": "Anna: The deploy pipeline is green again.\n"
    "Bohdan: I fixed the flaky integration test.\n",
    "2026-01-12 eng retro.txt": "Anna: The release slipped by two days.\n"
    "Chen: We need better staging data.\n",
}
FINANCE = {
    "2026-01-07 budget review.txt": "Dana: The quarterly budget is under plan.\n"
    "Eli: Travel costs went up again.\n",
}
ENG_IDS = {"2026-01-05-eng-standup", "2026-01-12-eng-retro"}
FINANCE_IDS = {"2026-01-07-budget-review"}


def _write_config(tmp_path: Path, first: str = "eng", second: str = "finance") -> None:
    text = CONFIG.format(first=first, second=second)
    (tmp_path / "mnv.yaml").write_text(text, encoding="utf-8")


def _meetings(tmp_path: Path, monkeypatch, extra: dict[str, dict[str, str]] | None = None) -> None:
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path)
    folders = {"eng": ENG, "finance": FINANCE, **(extra or {})}
    for folder, files in folders.items():
        target = tmp_path / "meetings" / folder
        target.mkdir(parents=True)
        for name, text in files.items():
            (target / name).write_text(text, encoding="utf-8")


def _run(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _sync_and_build(capsys) -> tuple[int, list[str], list[str]]:
    code, _, err = _run(capsys, "sync")
    assert (code, err) == (0, [])
    return _run(capsys, "build")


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


def _routing(tmp_path: Path) -> dict[str, tuple]:
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        rows = conn.execute(
            "SELECT meeting_id, decision, collection, basis, rule, reason FROM routing"
        ).fetchall()
    finally:
        conn.close()
    return {row[0]: row[1:] for row in rows}


def _insert_line(meeting_id: str, out: list[str]) -> bool:
    return any(
        line.startswith(f"{meeting_id}: ") and line.endswith(" segments") for line in out
    )


def test_build_two_collections_each_hold_only_their_own_meetings(tmp_path, monkeypatch, capsys):
    """COL-006 "Two collections": each store holds only its own meetings in every table."""
    _meetings(tmp_path, monkeypatch)

    code, out, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    for meeting_id in ENG_IDS | FINANCE_IDS:
        assert _insert_line(meeting_id, out)
    assert "saved: index/eng/layers.duckdb" in out
    assert "saved: index/finance/layers.duckdb" in out
    assert not any(line.startswith("held:") for line in out)
    assert _ids(_store(tmp_path, "eng")) == {table: ENG_IDS for table in STORE_TABLES}
    assert _ids(_store(tmp_path, "finance")) == {table: FINANCE_IDS for table in STORE_TABLES}
    assert _routing(tmp_path) == {
        **{meeting_id: ("collection", "eng", "rule", 1, "rule 1") for meeting_id in ENG_IDS},
        **{
            meeting_id: ("collection", "finance", "rule", 2, "rule 2")
            for meeting_id in FINANCE_IDS
        },
    }
    assert (tmp_path / "index" / ".build.lock").is_file()
    assert not (tmp_path / "index" / "eng" / "layers.duckdb.tmp").exists()


def test_second_build_reports_unchanged_and_rewrites_nothing(tmp_path, monkeypatch, capsys):
    """STO-002 through COL-006 and D-16: an unchanged build copies and writes no store."""
    _meetings(tmp_path, monkeypatch)
    assert _sync_and_build(capsys)[0] == 0
    before = {
        name: (_store(tmp_path, name).read_bytes(), _store(tmp_path, name).stat().st_mtime_ns)
        for name in ("eng", "finance")
    }

    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    assert out == [f"{meeting_id}: unchanged" for meeting_id in sorted(ENG_IDS)] + [
        f"{meeting_id}: unchanged" for meeting_id in sorted(FINANCE_IDS)
    ]
    after = {
        name: (_store(tmp_path, name).read_bytes(), _store(tmp_path, name).stat().st_mtime_ns)
        for name in ("eng", "finance")
    }
    assert after == before


def test_changed_rule_moves_meeting_on_next_build(tmp_path, monkeypatch, capsys):
    """COL-001 "When routing runs": after a rule change the meetings move, leaving no row."""
    _meetings(tmp_path, monkeypatch)
    assert _sync_and_build(capsys)[0] == 0
    eng_items, eng_terms = _term_items(_store(tmp_path, "eng"), ENG_IDS)
    finance_items, finance_terms = _term_items(_store(tmp_path, "finance"), FINANCE_IDS)
    # The moved meetings' items have terms rows before the move, so the check below bites.
    assert eng_items and eng_items <= eng_terms
    assert finance_items and finance_items <= finance_terms

    _write_config(tmp_path, first="finance", second="eng")
    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    for meeting_id in ENG_IDS | FINANCE_IDS:
        assert f"{meeting_id}: removed" in out
        assert _insert_line(meeting_id, out)
    assert _ids(_store(tmp_path, "eng")) == {table: FINANCE_IDS for table in STORE_TABLES}
    assert _ids(_store(tmp_path, "finance")) == {table: ENG_IDS for table in STORE_TABLES}
    # terms has no meeting id: the moved meetings' items must have left it too.
    _, eng_terms = _term_items(_store(tmp_path, "eng"), set())
    _, finance_terms = _term_items(_store(tmp_path, "finance"), set())
    assert not eng_items & eng_terms
    assert not finance_items & finance_terms
    assert _routing(tmp_path) == {
        **{meeting_id: ("collection", "finance", "rule", 1, "rule 1") for meeting_id in ENG_IDS},
        **{meeting_id: ("collection", "eng", "rule", 2, "rule 2") for meeting_id in FINANCE_IDS},
    }


def test_unmatched_file_is_held_and_not_stored(tmp_path, monkeypatch, capsys):
    """COL-001 "Nothing matches": with classify off, the file is held and stored nowhere."""
    other = {"2026-01-09 offsite.txt": "Fay: The offsite venue is booked.\n"}
    _meetings(tmp_path, monkeypatch, {"other": other})

    code, out, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    assert _routing(tmp_path)["2026-01-09-offsite"] == (
        "hold", None, "none", None, "no rule matched"
    )
    for name in ("eng", "finance"):
        stored = _ids(_store(tmp_path, name))
        assert all("2026-01-09-offsite" not in ids for ids in stored.values())
    assert not any(line.startswith("2026-01-09-offsite") for line in out)
    assert out[-1] == "held: 1"


def test_person_decision_wins_over_the_rules(tmp_path, monkeypatch, capsys):
    """COL-001 order (D-05): a person decision comes before every rule."""
    _meetings(tmp_path, monkeypatch)
    assert _run(capsys, "sync")[0] == 0
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        conn.executemany(
            "INSERT INTO person_decisions VALUES (?, ?, 't')",
            [("2026-01-05-eng-standup", "finance"), ("2026-01-12-eng-retro", None)],
        )
        conn.commit()
    finally:
        conn.close()

    code, out, err = _run(capsys, "build")

    assert (code, err) == (0, [])
    routing = _routing(tmp_path)
    assert routing["2026-01-05-eng-standup"] == ("collection", "finance", "person", None, "person")
    assert routing["2026-01-12-eng-retro"] == ("exclude", None, "person", None, "person")
    assert _ids(_store(tmp_path, "finance"))["meetings"] == FINANCE_IDS | {"2026-01-05-eng-standup"}
    assert "eng: no meetings" in out
    # Ticket 100, option A: a collection with no meetings gets an empty store.
    assert _ids(_store(tmp_path, "eng")) == {table: set() for table in STORE_TABLES}
