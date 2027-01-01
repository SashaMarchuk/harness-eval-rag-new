"""Stable source identities independent of the transcript's contents."""

import os
from hashlib import sha256
from pathlib import Path

from mnv.config import Config
from mnv.path_checks import source_path


def source_key(source: str, file_id: str) -> bytes:
    name = source.encode()
    return sha256(b"source\0" + len(name).to_bytes(8, "big") + name + file_id.encode()).digest()


def canonical_key(path: Path) -> bytes:
    """Return the one identity of a local file from its `source_path`, without storing the path."""
    # Sync records a name that is not UTF-8 with the same replacement text.
    return sha256(os.fsencode(path).decode("utf-8", "backslashreplace").encode()).digest()


def path_key(path: Path, listings: dict | None = None) -> bytes:
    return canonical_key(source_path(path, listings))


def file_key(config: Config, source: str, file_id: str, listings: dict | None = None) -> bytes:
    """Return the identity of a manifest row: its local path, else its source and file ID."""
    declared = config.sources.get(source)
    folder = declared.path if declared is not None and declared.type == "folder" else None
    path = Path(folder or "") / file_id
    return path_key(path, listings) if folder or path.is_absolute() else source_key(source, file_id)


def file_keys(config: Config, rows) -> dict[str, bytes]:
    """Return the identity of each manifest row by its meeting ID. The rows share one listing."""
    listings = {}
    return {row["meeting_id"]: file_key(config, row["source"], row["source_file_id"], listings) for row in rows}


def id_key(meeting_id: str) -> bytes:
    return sha256(b"meeting\0" + meeting_id.encode()).digest()


def removed_sources(conn, condition: str = "") -> set[bytes]:
    if not conn.execute("SELECT 1 FROM information_schema.tables WHERE table_name = 'removed_meetings'").fetchone():
        return set()
    return {row[0] for row in conn.execute(f"SELECT source_digest FROM removed_meetings {condition}").fetchall()}


def stored_sources(conn) -> dict[str, bytes]:
    """Return the source of each stored meeting. A row of an earlier release can have none."""
    from mnv.store import SOURCE_PREFIX

    tables = {row[0] for row in conn.execute("SELECT table_name FROM duckdb_tables() WHERE database_name = current_database()").fetchall()}
    sources = {}
    if "store_info" in tables:
        paths = conn.execute("SELECT key, value FROM store_info WHERE starts_with(key, ?)", [SOURCE_PREFIX])
        sources = {key.removeprefix(SOURCE_PREFIX): bytes.fromhex(value) for key, value in paths.fetchall()}
    if "active_sources" in tables:
        sources.update(conn.execute("SELECT meeting_id, source_digest FROM active_sources").fetchall())
    return sources


def blocked_sources(conn) -> set[bytes]:
    if not removed_sources(conn):
        return set()
    # The manifest controls restoration for managed records. Only local
    # records keep a source out of this store after another store restores it.
    columns = {row[0] for row in conn.execute("DESCRIBE removed_meetings").fetchall()}
    return removed_sources(conn, "WHERE NOT managed" if "managed" in columns else "")


def remember(conn, meeting_id: str, digest: bytes, *, named: bool = False) -> None:
    tables = {row[0] for row in conn.execute(
        "SELECT table_name FROM duckdb_tables() WHERE database_name = current_database()"
    ).fetchall()}
    if "active_sources" not in tables:
        conn.execute("CREATE TABLE active_sources (meeting_id VARCHAR PRIMARY KEY, source_digest BLOB NOT NULL)")
    stored = conn.execute("SELECT source_digest FROM active_sources WHERE meeting_id = ?", [meeting_id]).fetchone()
    if stored != (digest,):
        conn.execute("INSERT OR REPLACE INTO active_sources VALUES (?, ?)", [meeting_id, digest])
    if named and "removed_meetings" in tables:
        # Legacy stores only knew the meeting ID. A named restore supersedes that fallback.
        conn.execute("DELETE FROM removed_meetings WHERE source_digest IN (?, ?)", [digest, id_key(meeting_id)])


def select_removals(config, stores, sources, name, selected):
    """Follow the requested ID through live and removed source pairs in its scope."""
    from mnv import manifest

    requested = id_key(name)
    scope = [selected] if selected else stores
    keys = set()
    if selected is None:
        keys.update(manifest.removal_sources(config, requested))
        keys.add(sources.get(name))
    for root in scope:
        rows, _, removed = stores[root]
        keys.add(rows.get(name))
        keys.update(source for source, identifier in removed if identifier == requested)
    unknown = requested in keys
    keys.discard(None)
    keys.discard(requested)
    if not keys and not unknown and not any(name in stores[root][0] for root in scope):
        return None

    targets = {}
    aliases = {key: {requested} for key in keys}
    for root, (rows, _, _) in stores.items():
        targets[root] = {
            identifier: source for identifier, source in rows.items()
            if source in keys or (identifier == name and selected in (None, root))
        }
        for identifier, source in targets[root].items():
            if source is not None:
                aliases[source].add(id_key(identifier))
        for source, identifier in stores[root][2]:
            if source in keys:
                aliases[source].add(identifier)
    for identifier, source in sources.items():
        if source in keys:
            aliases[source].add(id_key(identifier))

    pairs = {}
    for root, names in targets.items():
        records = set()
        for identifier, source in names.items():
            if source is None:
                records.add((id_key(identifier), id_key(identifier)))
            else:
                records.update((source, alias) for alias in aliases[source])
        pairs[root] = records - stores[root][2]
    return targets, aliases, keys, pairs
