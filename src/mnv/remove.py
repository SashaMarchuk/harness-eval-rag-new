"""Permanently remove a meeting by publishing a fresh, filtered store."""

from contextlib import ExitStack, closing
from pathlib import Path

import duckdb

from mnv import manifest, remove_cache
from mnv.build import build_lock, staged_store
from mnv.config import Config
from mnv.diagnostics import Diagnostic
from mnv.removal_ids import id_key, source_key
from mnv.sources import known_stores
from mnv.store import DOC_DATE_PREFIX, FAILED_PREFIX, POLICY_PREFIX, StoreError, store_file

_OWNED = {
    "meetings", "segments", "windows", "utterances", "term_docs", "meeting_notes",
    "items", "enrichment_state", "active_sources",
}
_OTHER = {"store_info", "terms", "segment_notes", "removed_meetings"}


def _filter(conn, table, ids):
    if table in _OWNED:
        return "meeting_id IN (SELECT unnest(?))", [ids]
    if table == "store_info":
        return "key IN (SELECT unnest(?))", [
            [prefix + name for name in ids for prefix in (DOC_DATE_PREFIX, FAILED_PREFIX, POLICY_PREFIX)]
        ]
    if table == "terms":
        keys = conn.execute("SELECT item_type, item_id FROM old.term_docs WHERE meeting_id IN (SELECT unnest(?))",
                            [ids]).fetchall()
        if keys:
            return "(item_type, item_id) IN (SELECT unnest(?), unnest(?))", list(zip(*keys))
    if table == "segment_notes":
        rows = conn.execute("SELECT segment_id FROM old.segments WHERE meeting_id IN (SELECT unnest(?))",
                            [ids]).fetchall()
        return "segment_id IN (SELECT unnest(?))", [[row[0] for row in rows]]
    return "FALSE", []


def _copy(conn, path, targets, records):
    checks = {}
    filename = str(path.resolve()).replace("'", "''")
    conn.execute(f"ATTACH '{filename}' AS old (READ_ONLY)")
    catalog = conn.execute(
        "SELECT table_name, sql FROM duckdb_tables() WHERE database_name = 'old' AND schema_name = 'main'"
    ).fetchall()
    for table, ddl in catalog:
        if table not in _OWNED | _OTHER:
            raise StoreError(Diagnostic("unexpected table in {}", path))
        conn.execute(ddl)
        columns = conn.execute(f"DESCRIBE old.{table}").fetchall()
        names = ", ".join('"' + col[0].replace('"', '""') + '"' for col in columns)
        condition, args = checks[table] = _filter(conn, table, list(targets))
        conn.execute(f"INSERT INTO {table} ({names}) SELECT {names} FROM old.{table} WHERE NOT ({condition})", args)
    if targets:
        conn.execute("UPDATE meetings SET duplicate_of = NULL WHERE duplicate_of IN (SELECT unnest(?))", [list(targets)])
        conn.execute("CREATE TABLE IF NOT EXISTS removed_meetings (source_digest BLOB NOT NULL, id_digest BLOB NOT NULL)")
    for name, digest in targets.items():
        if digest in records:
            continue
        key = digest or id_key(name)
        conn.execute("DELETE FROM removed_meetings WHERE source_digest = ?", [key])
        conn.execute("INSERT INTO removed_meetings VALUES (?, ?)", [key, id_key(name)])
    return checks


def _verify(conn, root, meeting_id, checks):
    for table, (condition, args) in checks.items():
        if conn.execute(f"SELECT 1 FROM {table} WHERE {condition} LIMIT 1", args).fetchone():
            raise StoreError(Diagnostic("{} remains in {} ({})", meeting_id, root, table))


def _inspect(root):
    path = store_file(root)
    if not path.exists():
        return {}, {}, set(), set()
    if root.is_symlink() or path.is_symlink() or path.with_suffix(".duckdb.wal").exists():
        raise StoreError(Diagnostic("unsafe or uncheckpointed store {}", path))
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        tables = {row[0] for row in conn.execute("SHOW TABLES").fetchall()}
        if tables - _OWNED - _OTHER or "meetings" not in tables:
            raise StoreError(Diagnostic("unexpected store schema in {}", path))
        sources = {}
        synced = set()
        if "active_sources" in tables:
            sources = dict(conn.execute("SELECT meeting_id, source_digest FROM active_sources").fetchall())
            if "synced" in {row[0] for row in conn.execute("DESCRIBE active_sources").fetchall()}:
                synced = {row[0] for row in conn.execute("SELECT source_digest FROM active_sources WHERE synced").fetchall()}
        rows = dict(conn.execute("SELECT meeting_id, duplicate_of FROM meetings").fetchall())
        removed = set()
        if "removed_meetings" in tables:
            removed = {row[0] for row in conn.execute("SELECT id_digest FROM removed_meetings").fetchall()}
        return {name: sources.get(name) for name in rows}, rows, removed, synced


def _select(stores, files, name, selected):
    sources = {key: source_key(row["source"], row["source_file_id"]) for key, row in files.items()}
    keys = ({stores[selected][0].get(name)} if selected else
            {rows.get(name) for rows, _, _, _ in stores.values()} | {sources.get(name)})
    keys.discard(None)
    targets = {root: {key: digest for key, digest in rows.items()
                      if digest in keys or (key == name and selected in (None, root))}
               for root, (rows, _, _, _) in stores.items()}
    records = {digest: key for key, digest in sources.items() if digest in keys}
    for root, names in targets.items():
        for key, digest in names.items():
            if digest in stores[root][3]:
                records.setdefault(digest, key)
    return targets, records, keys


def remove_meeting(config: Config, meeting_id: str, store: Path | None, collection: str | None,
                   confirmed: bool) -> list[str]:
    if collection is not None and collection not in config.collections:
        raise StoreError(Diagnostic("unknown collection {}", collection))
    if not meeting_id.strip():
        raise StoreError(Diagnostic("missing meeting ID"))
    known = known_stores(config)
    if store:
        match = next((root for root in known if root.resolve() == store.resolve()), None)
        if match:
            known.remove(match)
            known.add(store)
    selected = store or (config.index_dir / collection if collection else None)
    roots = {store} if store else known
    with ExitStack() as locks:
        shared = {config.index_dir} if store in known and store.resolve() != config.index_dir.resolve() else set()
        if confirmed:
            for root in sorted(roots | shared):
                if root.is_dir():
                    locks.enter_context(build_lock(root, standalone=True))
            locks.enter_context(manifest.writer_lock(config.data_dir, locked_dir=config.index_dir))
        stores = {root: _inspect(root) for root in known | roots}
        files = manifest.files(config)
        targets, records, keys = _select({root: stores[root] for root in roots}, files, meeting_id, selected)
        managed = not store and (not selected or bool(stores[selected][0].get(meeting_id)))
        if not managed:
            records.clear()
        seen = any(id_key(meeting_id) in stores[root][2] for root in ({selected} if selected else roots))
        seen |= bool(collection and not targets[selected] and manifest.was_removed(config, meeting_id))
        if not (any(targets.values()) or records or seen or (managed and manifest.lookup(config, meeting_id))):
            raise StoreError(Diagnostic("meeting not found: {}", meeting_id))
        survivors = {key: row for key, row in files.items()
                     if source_key(row["source"], row["source_file_id"]) not in records}
        caches = {selected, config.index_dir} if collection and not managed else roots | shared
        indexes = roots if managed else {selected}
        deleted, kept, updates = remove_cache.inventory(
            config, caches, targets, survivors if managed else None, before=files, indexes=indexes)
        verb = "removed" if confirmed else "would remove"
        lines = ["Original source files and --record files are untouched."]
        for root, (rows, links, _, _) in stores.items():
            names = targets.get(root, {})
            lines.extend(f"{verb} {name} from {store_file(root)}" for name in names)
            if not selected and not names and store_file(root).exists():
                lines.append(f"compact {store_file(root)}")
            lines.extend(f"{name} stays and holds the same text" for name, link in links.items()
                         if name not in names and link in names)
            for name, digest in rows.items():
                if name not in names and (name == meeting_id or digest in keys):
                    lines.append(f"{name} stays in {store_file(root)}")
            if None in names.values():
                lines.append("Source provenance missing. Files with this meeting ID stay out "
                             "until you ingest one by name.")
        db = config.data_dir / manifest.MANIFEST_FILE
        for name in files.keys() - survivors.keys():
            lines.append(f"{verb} {name} from {db}")
        for name, row in survivors.items():
            if name == meeting_id or source_key(row["source"], row["source_file_id"]) in keys:
                lines.append(f"{name} stays in {db}")
                if row["cache_path"]:
                    kept.add(config.data_dir / row["cache_path"])
        if selected:
            lines.append(f"mnv remove {meeting_id} without an option removes all copies.")
        lines.extend(f"{verb} {path}" for path in sorted(deleted))
        lines.extend(f"update {path}" for path in sorted(updates))
        lines.extend(f"kept {path}" for path in sorted(kept))
        if not confirmed:
            return [*lines, "Use --yes to confirm."]
        remove_cache.cleanup(deleted, updates)
        # Preserve every requested ID until aliases in all stores are gone.
        for aliases in (True, False):
            if not aliases and managed and (records or db.exists()):
                manifest.erase(config, records)
            for root in sorted(roots, key=lambda path: (path == selected, path)):
                # Write the requested ID last when aliases share a local removal record.
                names = {key: targets[root][key] for key in sorted(targets[root], key=lambda key: key == meeting_id)
                         if (key != meeting_id and not store) == aliases}
                if names or (not aliases and not targets[root] and not selected and store_file(root).exists()):
                    with staged_store(store_file(root), fresh=True) as conn:
                        checks = _copy(conn, store_file(root), names, records)
                        _verify(conn, root, meeting_id, checks)
                    with closing(duckdb.connect(str(store_file(root)), read_only=True)) as published:
                        _verify(published, root, meeting_id, checks)
        current = manifest.files(config)
        if records.keys() & {source_key(row["source"], row["source_file_id"]) for row in current.values()}:
            raise StoreError(Diagnostic("{} remains in {}", meeting_id, db))
        remaining, _, pending = remove_cache.inventory(
            config, caches, {}, current if managed else None, before=files, indexes=indexes)
        for path in deleted | remaining | pending.keys():
            if path.exists():
                raise StoreError(Diagnostic("cached file remains: {}", path))
        return lines
