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
        assert other.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 1
        assert other.execute("SELECT meeting_id FROM files").fetchall() == [("weekly-sync",)]
    finally:
        other.close()
