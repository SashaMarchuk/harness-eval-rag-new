"""The SQLite manifest of synced files and the meeting id rule (SRC-003, SRC-004).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md
Schema version 2 (phase 39, D-14) adds the routing tables of COL-001 to COL-005:
openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md

One row per (source, source file id). Removed rows keep their meeting id, so an id
is never given to another meeting.
"""

import hashlib
import re
import sqlite3
import tempfile
import time
import unicodedata
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path

from mnv.diagnostics import Diagnostic
from mnv.path_checks import PathError, database_path

MANIFEST_FILE = "manifest.sqlite"
_BUSY_TIMEOUT = 30
SCHEMA_VERSION = 2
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
        CHECK (status IN ('new', 'changed', 'unchanged', 'removed', 'error', 'refused')),
    meeting_id      TEXT NOT NULL UNIQUE,
    origin          TEXT NOT NULL CHECK (origin IN ('sync', 'add')),
    format          TEXT,
    cache_path      TEXT,
    created_time    TEXT,
    source_path     TEXT,
    PRIMARY KEY (source, source_file_id)
);
CREATE TABLE IF NOT EXISTS drive_file_provenance (
    source          TEXT NOT NULL,
    source_file_id  TEXT NOT NULL,
    is_doc_export   INTEGER NOT NULL CHECK (is_doc_export IN (0, 1)),
    legacy_sha256   TEXT,
    legacy_created_time TEXT,
    PRIMARY KEY (source, source_file_id)
);
CREATE TABLE IF NOT EXISTS routing (
    meeting_id  TEXT PRIMARY KEY,
    decision    TEXT NOT NULL CHECK (decision IN ('collection', 'exclude', 'hold')),
    collection  TEXT,
    basis       TEXT NOT NULL CHECK (basis IN ('person', 'rule', 'score', 'none', 'error')),
    rule        INTEGER,
    reason      TEXT NOT NULL,
    scores      TEXT,
    date        TEXT,
    routed_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS person_decisions (
    meeting_id  TEXT PRIMARY KEY,
    collection  TEXT,
    decided_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS duplicate_pairs (
    collection  TEXT NOT NULL,
    meeting_a   TEXT NOT NULL,
    meeting_b   TEXT NOT NULL,
    similarity  REAL NOT NULL,
    PRIMARY KEY (collection, meeting_a, meeting_b)
);
CREATE TABLE IF NOT EXISTS classify_scores (
    sha256      TEXT NOT NULL,
    question    TEXT NOT NULL,
    score       REAL NOT NULL,
    PRIMARY KEY (sha256, question)
);
"""
_SEPARATORS = re.compile(r"(?:[^\w-]|_)+")


class ManifestError(Exception):
    """The manifest cannot be used; the command prints the message and exits 1."""


def _enable_wal(conn: sqlite3.Connection) -> None:
    # Concurrent first opens can get SQLITE_BUSY on the journal mode transition
    # without SQLite invoking its busy handler.
    deadline = time.monotonic() + _BUSY_TIMEOUT
    while True:
        try:
            mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            break
        except sqlite3.OperationalError as exc:
            if exc.sqlite_errorcode != sqlite3.SQLITE_BUSY or time.monotonic() >= deadline:
                raise
            time.sleep(0.05)
    if mode != "wal":
        raise ManifestError(Diagnostic("manifest needs a local filesystem (WAL mode unavailable)"))


def _manifest_file(data_dir: Path) -> Path:
    try:
        return database_path(data_dir, MANIFEST_FILE, "-wal", "-shm", "-journal")
    except PathError as exc:
        raise ManifestError(Diagnostic("invalid manifest path: {}", exc)) from exc


def open_manifest(data_dir: Path) -> sqlite3.Connection:
    """Open `<data_dir>/manifest.sqlite` in WAL mode, creating it when needed."""
    data_dir.mkdir(parents=True, exist_ok=True)
    # isolation_level=None: transactions are explicit (BEGIN IMMEDIATE per file).
    # The autocommit keyword does not exist on Python 3.11.
    conn = sqlite3.connect(_manifest_file(data_dir), timeout=_BUSY_TIMEOUT, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        _enable_wal(conn)
        # executescript commits first, so it runs outside any transaction.
        conn.executescript(SCHEMA)
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version < SCHEMA_VERSION or _missing_provenance_columns(conn) or _needs_refusal_status(conn):
            _migrate(conn)
    except BaseException:
        conn.close()
        raise
    return conn


@contextmanager
def manifest_snapshot(data_dir: Path) -> Iterator[sqlite3.Connection]:
    """Yield a private copy of the manifest, so a reader never writes the real one.

    COL-003: `mnv route --dry-run` changes nothing, even on a version 1 manifest that
    `open_manifest` would migrate. The real file is copied with the SQLite backup API,
    which also takes committed WAL pages; the copy is then opened and migrated in a
    temporary folder that is deleted afterwards. The source is opened with `mode=rw`, not
    `mode=ro`: only a read-write connection removes the `-wal` and `-shm` files it creates
    when it closes, so the data folder is left as it was. The backup writes nothing; only a
    WAL left by a crashed writer is folded into the main file on close, as `open_manifest` does.
    """
    source_uri = f"{_manifest_file(data_dir).resolve().as_uri()}?mode=rw"
    with tempfile.TemporaryDirectory(prefix="mnv-manifest-") as folder:
        copy_dir = Path(folder)
        with (
            closing(sqlite3.connect(source_uri, uri=True, timeout=30)) as source,
            closing(sqlite3.connect(copy_dir / MANIFEST_FILE)) as copy,
        ):
            source.backup(copy)
        with closing(open_manifest(copy_dir)) as conn:
            yield conn


def _missing_provenance_columns(conn: sqlite3.Connection) -> set[str]:
    columns = conn.execute("PRAGMA table_info(drive_file_provenance)")
    return {"legacy_sha256", "legacy_created_time"} - {row[1] for row in columns}


def _needs_refusal_status(conn: sqlite3.Connection) -> bool:
    schema = conn.execute("SELECT sql FROM sqlite_master WHERE name = 'files'").fetchone()[0]
    return "'refused'" not in schema


def _migrate(conn: sqlite3.Connection) -> None:
    """Upgrade older manifests, including those already tracking Drive exports."""
    # BEGIN IMMEDIATE serializes two processes opening an old manifest at once.
    conn.execute("BEGIN IMMEDIATE")
    try:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(files)")}
        if "source_path" not in columns:
            conn.execute("ALTER TABLE files ADD COLUMN source_path TEXT")
        if _needs_refusal_status(conn):
            conn.execute("ALTER TABLE files RENAME TO old_files")
            conn.execute(SCHEMA.split(";", 1)[0])
            columns = ", ".join(row[1] for row in conn.execute("PRAGMA table_info(files)"))
            conn.execute(f"INSERT INTO files ({columns}) SELECT {columns} FROM old_files")
            conn.execute("DROP TABLE old_files")
        for column in sorted(_missing_provenance_columns(conn)):
            conn.execute(f"ALTER TABLE drive_file_provenance ADD COLUMN {column} TEXT")
        if conn.execute("PRAGMA user_version").fetchone()[0] < SCHEMA_VERSION:
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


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
    raise ManifestError(Diagnostic("no free meeting id for {}", slug))


def now_utc() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
