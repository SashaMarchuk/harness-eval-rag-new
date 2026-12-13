"""The SQLite manifest of synced files and the meeting id rule (SRC-003, SRC-004).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md

One row per (source, source file id). Removed rows keep their meeting id, so an id
is never given to another meeting.
"""

import hashlib
import re
import sqlite3
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

MANIFEST_FILE = "manifest.sqlite"
SCHEMA_VERSION = 1
SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    source          TEXT NOT NULL,
    source_file_id  TEXT NOT NULL,
    name            TEXT NOT NULL,
    modified_time   TEXT,
    size            INTEGER NOT NULL,
    sha256          TEXT NOT NULL,
    first_sync      TEXT NOT NULL,
    last_sync       TEXT NOT NULL,
    status          TEXT NOT NULL
        CHECK (status IN ('new', 'changed', 'unchanged', 'removed', 'error')),
    meeting_id      TEXT NOT NULL UNIQUE,
    origin          TEXT NOT NULL CHECK (origin IN ('sync', 'add')),
    format          TEXT,
    cache_path      TEXT,
    created_time    TEXT,
    PRIMARY KEY (source, source_file_id)
);
"""
_SEPARATORS = re.compile(r"(?:[^\w-]|_)+")


class ManifestError(Exception):
    """The manifest cannot be used; the command prints the message and exits 1."""


def open_manifest(data_dir: Path) -> sqlite3.Connection:
    """Open `<data_dir>/manifest.sqlite` in WAL mode, creating it when needed."""
    data_dir.mkdir(parents=True, exist_ok=True)
    # isolation_level=None: transactions are explicit (BEGIN IMMEDIATE per file).
    # The autocommit keyword does not exist on Python 3.11.
    conn = sqlite3.connect(data_dir / MANIFEST_FILE, timeout=30, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        if conn.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
            raise ManifestError("manifest needs a local filesystem (WAL mode unavailable)")
        conn.executescript(SCHEMA)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    except BaseException:
        conn.close()
        raise
    return conn


def name_suffix(name: str) -> str:
    """Return the suffix of one file name, as `PurePosixPath(name).suffix` would.

    A Drive name may hold `/`, so the name is not read as a path: `2026/11 sync.vtt`
    has the suffix `.vtt`, and a dot followed by a `/` starts no suffix.
    """
    dot = name.rfind(".")
    if 0 < dot < len(name) - 1 and "/" not in name[dot:]:
        return name[dot:]
    return ""


def meeting_slug(name: str, *, strip_suffix: bool = True) -> str:
    """Apply the SRC-004 id rule to a file name: `Weekly Sync.txt` gives `weekly-sync`."""
    stem = name[: len(name) - len(name_suffix(name))] if strip_suffix else name
    # NFC first: macOS can report decomposed names whose combining marks are not \w.
    stem = unicodedata.normalize("NFC", stem).lower()
    return _SEPARATORS.sub("-", stem).strip("-") or "meeting"


def clash_hex(source: str, source_file_id: str) -> str:
    return hashlib.sha256(f"{source}\n{source_file_id}".encode()).hexdigest()


def assign_meeting_id(
    conn: sqlite3.Connection,
    source: str,
    source_file_id: str,
    name: str,
    *,
    strip_suffix: bool = True,
) -> str:
    """Return the first free id for a new key; the caller holds the write transaction."""
    slug = meeting_slug(name, strip_suffix=strip_suffix)
    digest = clash_hex(source, source_file_id)
    for candidate in (slug, f"{slug}-{digest[:8]}", f"{slug}-{digest[:16]}", f"{slug}-{digest}"):
        taken = conn.execute("SELECT 1 FROM files WHERE meeting_id = ?", (candidate,)).fetchone()
        if taken is None:
            return candidate
    raise ManifestError(f"no free meeting id for {slug}")


def now_utc() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
