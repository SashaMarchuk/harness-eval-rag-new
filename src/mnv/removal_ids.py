"""Stable source identities independent of the transcript's contents."""

from hashlib import sha256
from pathlib import Path


def source_key(source: str, file_id: str) -> bytes:
    name = source.encode()
    return sha256(b"source\0" + len(name).to_bytes(8, "big") + name + file_id.encode()).digest()


def path_key(path: Path) -> bytes:
    return sha256(b"path\0" + str(path.resolve()).encode()).digest()


def id_key(meeting_id: str) -> bytes:
    return sha256(b"meeting\0" + meeting_id.encode()).digest()


def blocked_sources(conn) -> set[bytes]:
    if not conn.execute("SELECT 1 FROM information_schema.tables WHERE table_name = 'removed_meetings'").fetchone():
        return set()
    return {row[0] for row in conn.execute("SELECT source_digest FROM removed_meetings").fetchall()}


def remember(conn, meeting_id: str, digest: bytes, *, synced: bool, unchanged: bool = False,
             local_path: Path | None = None, named: bool = False) -> None:
    tables = {row[0] for row in conn.execute(
        "SELECT table_name FROM duckdb_tables() WHERE database_name = current_database()"
    ).fetchall()}
    previous = None
    if "active_sources" not in tables:
        conn.execute("CREATE TABLE active_sources (meeting_id VARCHAR PRIMARY KEY, source_digest BLOB NOT NULL,"
                     " synced BOOLEAN NOT NULL)")
    else:
        columns = conn.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'active_sources'"
        ).fetchall()
        if ("synced",) not in columns:
            conn.execute("ALTER TABLE active_sources ADD COLUMN synced BOOLEAN DEFAULT FALSE")
        previous = conn.execute(
            "SELECT source_digest, synced FROM active_sources WHERE meeting_id = ?", [meeting_id]
        ).fetchone()
    if previous != (digest, synced) and (not unchanged or previous is None or previous[0] == digest):
        conn.execute("INSERT OR REPLACE INTO active_sources VALUES (?, ?, ?)", [meeting_id, digest, synced])
    if named and "removed_meetings" in tables:
        # Legacy stores only knew the meeting ID. A named restore supersedes that fallback.
        # A direct import can acquire a synced identity between removal and restoration.
        local = path_key(local_path) if local_path is not None else digest
        conn.execute("DELETE FROM removed_meetings WHERE source_digest IN (?, ?, ?)",
                     [digest, local, id_key(meeting_id)])
