"""The manifest schema and the meeting id rule (SRC-003, SRC-004).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md
"""

import hashlib
import sqlite3
import unicodedata

import pytest

from mnv.manifest import (
    SCHEMA_VERSION,
    ManifestError,
    assign_meeting_id,
    clash_hex,
    meeting_slug,
    open_manifest,
)


@pytest.fixture
def conn(tmp_path):
    connection = open_manifest(tmp_path / "d")
    try:
        yield connection
    finally:
        connection.close()


def _insert(conn: sqlite3.Connection, key: str, meeting_id: str, status: str = "new") -> None:
    conn.execute(
        "INSERT INTO files (source, source_file_id, name, size, sha256, first_sync,"
        " last_sync, status, meeting_id, origin)"
        " VALUES ('team', ?, ?, 0, ?, 't', 't', ?, ?, 'sync')",
        (key, key.rsplit("/", 1)[-1], "0" * 64, status, meeting_id),
    )


@pytest.mark.parametrize(
    ("name", "strip_suffix", "expected"),
    [
        ("Weekly Sync.txt", True, "weekly-sync"),
        ("Нарада.txt", True, "нарада"),
        (unicodedata.normalize("NFD", "Зустріч й.txt"), True, "зустріч-й"),
        ("___.txt", True, "meeting"),
        ("a__b--c.txt", True, "a-b--c"),
        ("Q3 plan v2.1", False, "q3-plan-v2-1"),
        # A Drive name may hold "/": it is one name, not a path.
        ("2026/11 sync.vtt", True, "2026-11-sync"),
        ("v1.0/notes", True, "v1-0-notes"),
        ("a.", True, "a"),
        (".hidden", True, "hidden"),
    ],
)
def test_meeting_slug_rule(name, strip_suffix, expected):
    assert meeting_slug(name, strip_suffix=strip_suffix) == expected


def test_meeting_slug_input_is_really_decomposed():
    decomposed = unicodedata.normalize("NFD", "Зустріч й.txt")
    assert decomposed != "Зустріч й.txt"
    assert meeting_slug(decomposed) == unicodedata.normalize("NFC", "зустріч-й")


def test_clash_hex_matches_the_spec_formula():
    for source, source_file_id in (("b", "Weekly Sync.txt"), ("team", "b/Weekly Sync.txt")):
        expected = hashlib.sha256(f"{source}\n{source_file_id}".encode()).hexdigest()
        assert clash_hex(source, source_file_id) == expected
    assert clash_hex("b", "Weekly Sync.txt")[:8] == "57ea6b9d"
    assert clash_hex("team", "b/Weekly Sync.txt")[:8] == "c77a0954"


def test_assign_meeting_id_falls_back_to_longer_suffixes(conn):
    key = "b/Weekly Sync.txt"
    digest = clash_hex("team", key)
    # Removed rows still hold their ids, so they block the shorter candidates too.
    _insert(conn, "a/Weekly Sync.txt", "weekly-sync", status="removed")
    _insert(conn, "c/Weekly Sync.txt", f"weekly-sync-{digest[:8]}", status="removed")

    assert assign_meeting_id(conn, "team", key, "Weekly Sync.txt") == f"weekly-sync-{digest[:16]}"

    _insert(conn, "d/Weekly Sync.txt", f"weekly-sync-{digest[:16]}")
    assert assign_meeting_id(conn, "team", key, "Weekly Sync.txt") == f"weekly-sync-{digest}"

    _insert(conn, "e/Weekly Sync.txt", f"weekly-sync-{digest}")
    with pytest.raises(ManifestError):
        assign_meeting_id(conn, "team", key, "Weekly Sync.txt")


def test_empty_slug_gives_meeting_then_a_clash_suffix(conn):
    assert assign_meeting_id(conn, "team", "___.txt", "___.txt") == "meeting"
    _insert(conn, "___.txt", "meeting")

    second = assign_meeting_id(conn, "team", "-.txt", "-.txt")
    assert second == "meeting-" + clash_hex("team", "-.txt")[:8]


def test_manifest_is_wal_with_unique_meeting_ids(tmp_path, conn):
    _insert(conn, "a.txt", "weekly-sync")
    with pytest.raises(sqlite3.IntegrityError):
        _insert(conn, "b.txt", "weekly-sync")

    other = sqlite3.connect(tmp_path / "d" / "manifest.sqlite")
    try:
        assert other.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert other.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 2
        assert other.execute("SELECT meeting_id FROM files").fetchall() == [("weekly-sync",)]
    finally:
        other.close()


_VERSION_1_FILES = """
CREATE TABLE files (
    source TEXT NOT NULL, source_file_id TEXT NOT NULL, name TEXT NOT NULL,
    modified_time TEXT, size INTEGER NOT NULL, sha256 TEXT NOT NULL,
    first_sync TEXT NOT NULL, last_sync TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('new', 'changed', 'unchanged', 'removed', 'error')),
    meeting_id TEXT NOT NULL UNIQUE, origin TEXT NOT NULL CHECK (origin IN ('sync', 'add')),
    format TEXT, cache_path TEXT, created_time TEXT,
    PRIMARY KEY (source, source_file_id)
);
"""


def _schema(path) -> tuple[int, list[tuple]]:
    other = sqlite3.connect(path)
    try:
        version = other.execute("PRAGMA user_version").fetchone()[0]
        return version, other.execute(
            "SELECT type, name, sql FROM sqlite_master ORDER BY name"
        ).fetchall()
    finally:
        other.close()


def test_version_1_manifest_migrates_to_version_2(tmp_path):
    """D-14: a version 1 manifest keeps its rows and gains source_path and the routing tables."""
    data_dir = tmp_path / "d"
    data_dir.mkdir()
    path = data_dir / "manifest.sqlite"
    old = sqlite3.connect(path)
    try:
        old.executescript(_VERSION_1_FILES)
        old.execute(
            "INSERT INTO files VALUES ('team', 'a.txt', 'a.txt', NULL, 3, ?, 't', 't', 'new',"
            " 'a', 'sync', NULL, 'cache/team/x.txt', NULL)",
            ("0" * 64,),
        )
        old.execute("PRAGMA user_version = 1")
        old.commit()
    finally:
        old.close()

    conn = open_manifest(data_dir)
    try:
        row = conn.execute("SELECT * FROM files").fetchone()
        tables = {
            item[0]
            for item in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
    finally:
        conn.close()
    assert row["meeting_id"] == "a"
    assert row["cache_path"] == "cache/team/x.txt"
    assert row.keys()[-1] == "source_path"
    assert row["source_path"] is None
    assert {"routing", "person_decisions", "duplicate_pairs", "classify_scores"} <= tables
    migrated = _schema(path)
    assert migrated[0] == 2

    # A second open finds version 2 and changes neither the schema nor the row.
    again = open_manifest(data_dir)
    try:
        assert tuple(again.execute("SELECT * FROM files").fetchone()) == tuple(row)
    finally:
        again.close()
    assert _schema(path) == migrated
