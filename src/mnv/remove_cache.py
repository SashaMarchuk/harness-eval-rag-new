"""Inventory reserved names without following links or modifying files."""

import json
import re
import shutil

from jsonschema.validators import validator_for

from mnv.config import DEFAULT_SUFFIXES
from mnv.enrich import MEETING_SCHEMA, SEGMENT_SCHEMA, live_sources
from mnv.enrich_cache import write_entry
from mnv.path_checks import TEMP_PREFIX, PathError, cache_path
from mnv.sources import cache_name, escaped
from mnv.store import STORE_FILE

_HEX = "[0-9a-fA-F]{64}"
_STAGED = {STORE_FILE + ".tmp", STORE_FILE + ".tmp.wal"}
_INDEX = {"version", "params", "meetings", "chunks", "postings"}


def _entries(folder):
    if folder.is_symlink():
        raise PathError(f"linked cache: {escaped(str(folder))}")
    if folder.is_dir():
        for path in folder.iterdir():
            if path.is_symlink():
                raise PathError(f"linked cache entry: {escaped(str(path))}")
            yield path


def _reserved(name, suffix):
    return name.startswith(TEMP_PREFIX) or re.fullmatch(_HEX + suffix, name)


def _json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, RecursionError):
        return None


def _summary(entry, live):
    if not isinstance(entry, dict) or not entry.keys() <= {"source", "reply", "owners", "multi_segment"}:
        return None
    source = entry.get("source")
    owners = entry.get("owners", [source])
    reply = entry.get("reply")
    if not isinstance(source, str) or not re.fullmatch(_HEX, source) or not isinstance(reply, dict):
        return None
    if (not isinstance(entry.get("multi_segment", False), bool)
            or not isinstance(owners, list) or not all(isinstance(owner, str) for owner in owners)):
        return None
    schema = SEGMENT_SCHEMA if "items" in reply else MEETING_SCHEMA
    keep = sorted(live.intersection(owners))
    if not keep or not validator_for(schema)(schema).is_valid(reply):
        return None
    if keep != owners:
        return {**entry, "owners": keep}
    return entry


def staging(root):
    """What an interrupted ingest or build leaves behind: a whole store, also where none was published."""
    return {path for path in (root.iterdir() if root.is_dir() else ())
            if path.name.startswith(".layers-") or path.name in _STAGED}


def inventory(config, roots, removals, files, *, before=None, indexes=None):
    deleted, kept, updates = set(), set(), {}
    for root in roots:
        for path in _entries(root / ".translations"):
            (deleted if path.is_file() and _reserved(path.name, "") else kept).add(path)
    for root in roots if indexes is None else indexes:
        index = root / "index.json"
        if index.is_file() and not index.is_symlink():
            value = _json(index)
            (deleted if isinstance(value, dict) and _INDEX <= value.keys() else kept).add(index)
        for path in staging(root):
            (kept if path.is_symlink() else deleted).add(path)
    if files is None:
        return deleted, kept, updates
    removed = {root.resolve(): ids for root, ids in removals.items()}
    folder = config.data_dir / "enrich-cache"
    live = live_sources(config, removed) if folder.is_dir() else set()
    for path in _entries(folder):
        if not path.is_file() or not _reserved(path.name, r"\.json"):
            kept.add(path)
        elif path.name.startswith(TEMP_PREFIX) or (entry := _summary(original := _json(path), live)) is None:
            deleted.add(path)
        elif entry != original:
            updates[path] = entry
        else:
            kept.add(path)
    references = {cache_path(config.data_dir, row["source"], row["cache_path"])
                  for row in files.values() if row["cache_path"]}
    # Only sync names for known sources, including stale formats and temporary generations.
    generated = set()
    for row in (before or files).values():
        source = row["source"]
        directory = config.data_dir / "cache" / source
        suffixes = set(DEFAULT_SUFFIXES)
        if source in config.sources:
            suffixes.update(config.sources[source].suffixes)
        generated.update(directory / cache_name(row["source_file_id"], suffix) for suffix in suffixes)
        if row["cache_path"]:
            generated.add(cache_path(config.data_dir, source, row["cache_path"]))
    for directory in _entries(config.data_dir / "cache"):
        if not directory.is_dir():
            kept.add(directory)
            continue
        for path in _entries(directory):
            base, _, suffix = path.name[1:].rpartition(".")
            temporary = (path.name.startswith(".") and directory / base in generated
                         and re.fullmatch(r"tmp|[a-z0-9_]{8}", suffix))
            reserved = path in generated or temporary
            (deleted if path.is_file() and reserved and path not in references else kept).add(path)
    return deleted, kept, updates


def cleanup(deleted, updates):
    for path in sorted(deleted):
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
        if path.exists():
            raise PathError(f"cached file remains: {escaped(str(path))}")
    for path, entry in updates.items():
        write_entry(path.parent, path.stem, entry)
