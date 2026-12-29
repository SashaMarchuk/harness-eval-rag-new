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
    # The manifest controls restoration for managed records. Only local
    # records keep a source out of this store after another store restores it.
    columns = {row[0] for row in conn.execute("DESCRIBE removed_meetings").fetchall()}
    condition = "WHERE NOT managed" if "managed" in columns else ""
    return {row[0] for row in conn.execute(f"SELECT source_digest FROM removed_meetings {condition}").fetchall()}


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


def select_removals(config, stores, files, name, selected):
    """Follow the requested ID through live and removed source pairs in its scope."""
    from mnv import manifest
    from mnv.diagnostics import Diagnostic
    from mnv.store import StoreError

    requested = id_key(name)
    sources = {key: source_key(row["source"], row["source_file_id"]) for key, row in files.items()}
    scope = [selected] if selected else stores
    keys = set()
    if selected is None:
        keys.update(manifest.removal_sources(config, requested))
        keys.add(sources.get(name))
    for root in scope:
        rows, _, removed, _ = stores[root]
        keys.add(rows.get(name))
        keys.update(source for source, identifier in removed if identifier == requested)
    unknown = requested in keys
    keys.discard(None)
    keys.discard(requested)
    if not keys and not unknown and not any(name in stores[root][0] for root in scope):
        raise StoreError(Diagnostic("meeting not found: {}", name))

    targets = {}
    aliases = {key: {requested} for key in keys}
    synced = set(sources.values())
    for root, (rows, _, _, known) in stores.items():
        synced.update(known)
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
    return targets, {key: aliases[key] for key in keys & synced}, keys, pairs
