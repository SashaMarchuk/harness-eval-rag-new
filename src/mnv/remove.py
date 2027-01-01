"""Permanently remove a meeting by publishing a fresh, filtered store."""

import shlex
from contextlib import closing, nullcontext
from pathlib import Path

import duckdb

from mnv import manifest, remove_cache
from mnv.build import staged_store, store_locks
from mnv.config import Config
from mnv.diagnostics import Diagnostic
from mnv.removal_ids import file_keys, select_removals, stored_sources
from mnv.sources import escaped, known_stores, user_store
from mnv.store import (
    DOC_DATE_PREFIX,
    FAILED_PREFIX,
    POLICY_PREFIX,
    SOURCE_PREFIX,
    StoreError,
    store_file,
    torn_log,
)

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
            [prefix + name for name in ids for prefix in (SOURCE_PREFIX, DOC_DATE_PREFIX, FAILED_PREFIX, POLICY_PREFIX)]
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


def _copy(conn, path, targets, pairs):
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
    for pair in sorted(pairs):
        conn.execute("INSERT INTO removed_meetings (source_digest, id_digest) VALUES (?, ?)", pair)
    return checks


def _verify(conn, root, meeting_id, checks):
    for table, (condition, args) in checks.items():
        if conn.execute(f"SELECT 1 FROM {table} WHERE {condition} LIMIT 1", args).fetchone():
            raise StoreError(Diagnostic("{} remains in {} ({})", meeting_id, root, table))


def _inspect(root):
    path = store_file(root)
    if not path.exists():
        return {}, {}, set()
    if path.is_symlink():
        raise StoreError(Diagnostic("linked store {}", path))
    if path.with_suffix(".duckdb.wal").exists():
        hint = f"Run mnv ingest with one of your files and --store {shlex.quote(str(root))}, then repeat the removal. "
        raise StoreError(Diagnostic("store {} has unsaved changes. {}If they stay, {}", path, hint, torn_log(path)))
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        tables = {row[0] for row in conn.execute("SHOW TABLES").fetchall()}
        if tables - _OWNED - _OTHER or "meetings" not in tables:
            raise StoreError(Diagnostic("unexpected store schema in {}", path))
        sources = stored_sources(conn)
        rows = dict(conn.execute("SELECT meeting_id, duplicate_of FROM meetings").fetchall())
        records = "SELECT source_digest, id_digest FROM removed_meetings" if "removed_meetings" in tables else "SELECT 1 LIMIT 0"
        return {name: sources.get(name) for name in rows}, rows, set(conn.execute(records).fetchall())


def _outside(home, keys):
    """Name the copies in the store of the user's data folder, which is not one of this project's."""
    try:
        rows = _inspect(home)[0]
    except (StoreError, duckdb.Error, OSError):
        return [f"cannot read {store_file(home)}. It can still hold a copy."]
    return [f"{name} stays in {store_file(home)}. Run mnv remove {shlex.quote(name)} --store "
            f"{shlex.quote(str(home))} to remove it there." for name, digest in rows.items() if digest in keys]


def remove_meeting(config: Config, meeting_id: str, store: Path | None, collection: str | None,
                   confirmed: bool) -> list[str]:
    if collection is not None and collection not in config.collections:
        raise StoreError(Diagnostic("unknown collection {}", collection))
    if not meeting_id.strip():
        raise StoreError(Diagnostic("missing meeting ID"))
    # A store folder can be a link. Work on its target, and on each folder once.
    option = store or (config.index_dir / collection if collection else None)
    folders = {root.resolve(): root.resolve() if root.is_symlink() else root
               for root in [*known_stores(config), *([option] if option else [])]}
    known = {folders[root.resolve()] for root in known_stores(config)}
    index = folders[config.index_dir.resolve()]
    selected = folders[option.resolve()] if option else None
    roots = {selected} if store else known
    shared = {index} if selected in known else set()
    with store_locks(roots | shared, config.data_dir) if confirmed else nullcontext():
        stores = {root: _inspect(root) for root in folders.values()}
        verb = "removed" if confirmed else "would remove"
        files = manifest.files(config)
        sources = file_keys(config, files.values())
        selection = select_removals(
            config, {root: stores[root] for root in roots}, sources, meeting_id, selected)
        if selection is None:
            leftovers = {path for root in roots for path in remove_cache.staging(root) if not path.is_symlink()}
            if confirmed:
                remove_cache.cleanup(leftovers, {})
            found = [f"{verb} {escaped(str(path))}" for path in sorted(leftovers)]
            raise StoreError(Diagnostic("meeting not found: {}", "; ".join([meeting_id, *found])))
        targets, records, keys, pairs = selection
        managed = not store and (not selected or bool(keys))
        if not managed:
            records.clear()
        survivors = {key: row for key, row in files.items() if sources[key] not in records}
        caches = {selected, index} if collection and not managed else roots | shared
        indexes = roots if managed else {selected}
        deleted, kept, updates = remove_cache.inventory(
            config, caches, targets, survivors if managed else None, before=files, indexes=indexes)
        lines = ["Original source files and --record files are untouched."]
        for root, (rows, links, _) in stores.items():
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
        if (home := user_store(config)).resolve() not in folders:
            lines.extend(_outside(home, keys))
        db = config.data_dir / manifest.MANIFEST_FILE
        for name in files.keys() - survivors.keys():
            lines.append(f"{verb} {name} from {db}")
        for name, row in survivors.items():
            if name == meeting_id or sources[name] in keys:
                lines.append(f"{name} stays in {db}")
                if row["cache_path"]:
                    kept.add(config.data_dir / row["cache_path"])
        if selected:
            lines.append(f"mnv remove {meeting_id} without an option removes it from every store of this project.")
        lines.extend(f"{verb} {path}" for path in sorted(deleted))
        lines.extend(f"update {path}" for path in sorted(updates))
        lines.extend(f"kept {path}" for path in sorted(kept))
        if not any(targets.values()) and survivors == files:
            lines.append(f"{meeting_id} already removed")
        if not confirmed:
            return [*map(escaped, lines), "Use --yes to confirm."]
        remove_cache.cleanup(deleted, updates)
        if managed and (records or db.exists()):
            manifest.erase(config, records)
        for root in sorted(roots, key=lambda path: (path == selected, path)):
            names = targets[root]
            if names or (not selected and store_file(root).exists()):
                with staged_store(store_file(root), fresh=True) as conn:
                    checks = _copy(conn, store_file(root), names, pairs[root])
                    _verify(conn, root, meeting_id, checks)
                with closing(duckdb.connect(str(store_file(root)), read_only=True)) as published:
                    _verify(published, root, meeting_id, checks)
        current = manifest.files(config)
        if not records.keys().isdisjoint(file_keys(config, current.values()).values()):
            raise StoreError(Diagnostic("{} remains in {}", meeting_id, db))
        remaining, _, pending = remove_cache.inventory(
            config, caches, {}, current if managed else None, before=files, indexes=indexes)
        for path in deleted | remaining | pending.keys():
            if path.exists():
                raise StoreError(Diagnostic("cached file remains: {}", escaped(str(path))))
        return [*map(escaped, lines)]
