"""Sync configured sources into the cache and the manifest.

SRC-001, SRC-002, SRC-003, SRC-005, SRC-009. Requirement text:
openspec/changes/add-providers-and-readers/specs/sources/spec.md

A sync reads source files and writes the cache and manifest under the shared
writer lock. Each accepted file is read with the reader that
the source `format` names, or else the SRC-005 order, and gets one `parsed` summary line.
"""

import hashlib
import os
import sqlite3
import sys
from collections.abc import Collection
from contextlib import closing, suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile

from mnv import gdrive
from mnv.config import INDEX_DIR_DEFAULT, Config, SourceConfig
from mnv.diagnostics import Diagnostic
from mnv.ingest import ReaderRefusal, format_parse_report, parse_transcript_bytes, read_bytes
from mnv.limits import DEFAULT_LIMITS, Limits
from mnv.manifest import (
    ManifestError,
    assign_meeting_id,
    name_suffix,
    now_utc,
    open_manifest,
    writer_lock,
)
from mnv.path_checks import PathError, cache_path, check_name, child, contained
from mnv.removal_ids import file_key
from mnv.search import strip_control_chars


class SourceError(Exception):
    """A whole source cannot be listed; the sync reports it and goes on."""


class CacheInputError(SourceError):
    """A directly named file is inside a reserved cache."""


def user_store(config: Config) -> Path:
    """The store folder in the user's data folder (STO-003). Nothing is created."""
    if os.environ.get("MNV_HOME") and "MNV_HOME" not in config.diagnostic_credential_names:
        return Path(os.environ["MNV_HOME"])
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "mnv"
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "mnv"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "mnv"


def default_store(config: Config) -> Path:
    """The store that a command without an option opens (STO-003). Nothing is created."""
    from mnv.store import store_file

    project = config.index_dir
    if (config.index_dir_explicit or project != Path(INDEX_DIR_DEFAULT)
            or config.collections or store_file(project).is_file()):
        return project
    return user_store(config)


def configured_stores(config: Config) -> set[Path]:
    return {default_store(config), config.index_dir, *(child(config.index_dir, name) for name in config.collections)}


def known_stores(config: Config) -> set[Path]:
    """Every store of the project (STO-004). The user's data folder counts only as the default store."""
    return {*configured_stores(config), *stored_folders(config)}


def stored_folders(config: Config) -> list[Path]:
    """Every folder that can hold a store, also of a collection that left the configuration."""
    if not config.index_dir.exists():
        return []
    # A name with a leading dot is never a collection. It can hold an interrupted write.
    names = [entry.name for entry in sorted(config.index_dir.iterdir())
             if not entry.name.startswith(".") and (entry.is_symlink() or entry.is_dir())]
    folders = [config.index_dir]
    for name in names:
        try:
            folders.append(child(config.index_dir, name))
        except PathError as exc:
            raise PathError(f"{escaped(name)}: {exc}") from None
    return [folder for folder in folders if folder.is_dir()]


def cache_roots(config: Config, store: Path | None = None) -> set[Path]:
    stores = {*configured_stores(config), user_store(config)}
    if store is not None:
        stores.add(store)
    return {
        config.data_dir / "cache",
        config.data_dir / "enrich-cache",
        *(directory / ".translations" for directory in stores),
    }


def in_cache(path: Path, roots: Collection[Path]) -> bool:
    resolved = path.resolve()
    # An explicit store may be outside the configured list.
    if ".translations" in path.parts or ".translations" in resolved.parts:
        return True
    absolute = path.absolute()
    return any(
        resolved.is_relative_to(root.resolve()) or absolute.is_relative_to(root.absolute())
        for root in roots
    )


def check_input(path: Path, roots: Collection[Path]) -> None:
    if in_cache(path, roots):
        raise CacheInputError("this folder belongs to mnv; move the file elsewhere")


# What one file's cache and manifest write can raise; it fails that file only (SRC-003).
RECORD_ERRORS = (OSError, sqlite3.Error, ManifestError, UnicodeError, PathError)


@dataclass
class FolderListing:
    entries: list[tuple[str, Path | None]]
    complete: bool = True
    problems: list[str] = field(default_factory=list)


@dataclass
class SyncResult:
    lines: list[str] = field(default_factory=list)
    refusals: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        return bool(self.errors) or any(line.startswith("error\t") for line in self.lines)


LEGACY_INDEX_NAME = "index.json"


def accepted(name: str, suffixes: Collection[str]) -> bool:
    """SRC-002: no leading dot, and an exact (case-sensitive) suffix match."""
    # IDX-001 reserves the legacy keyword index even in JSON transcript folders.
    return name != LEGACY_INDEX_NAME and not name.startswith(".") and name_suffix(name) in suffixes


def format_line(status: str, source: str, label: str, detail: str | None = None) -> str:
    fields = (status, source, label) if detail is None else (status, source, label, detail)
    # A name holding a tab, a newline or a Unicode line separator (U+2028, U+2029)
    # must not split or forge an output line.
    normalized = [
        strip_control_chars(value).replace("\u2028", " ").replace("\u2029", " ")
        for value in fields
    ]
    if status == "error" and isinstance(detail, Diagnostic):
        # Keep the reason structured for stderr while retaining the sync output format.
        return Diagnostic("error\t{}\t{}\t{}", normalized[1], normalized[2], detail)
    return "\t".join(normalized)


def parse_summary(content: bytes, *, filename: str | None, format: str | None, limits: Limits = DEFAULT_LIMITS) -> str:
    """Read the bytes with the named reader, else the SRC-005 order; return the SRC-009 summary.

    Raises ValueError, including EmptyTranscriptError and UnicodeDecodeError, when the
    file cannot be read.
    """
    report = parse_transcript_bytes(content, filename=filename, format=format, limits=limits).report
    return format_parse_report(report)


def parse_error_reason(exc: ValueError) -> str:
    """The reason printed for a file that cannot be read, on one line."""
    if isinstance(exc, UnicodeDecodeError):
        # The codec message names an internal codec and byte offsets; give a stable text.
        return Diagnostic("cannot decode the file as UTF-8 or UTF-16")
    if len(exc.args) == 1 and isinstance(exc.args[0], Diagnostic):
        return exc.args[0]
    return " ".join(str(exc).split()) or Diagnostic("cannot read")


def safe_name(name: str) -> str:
    """Return a file name as valid UTF-8; bytes that are not UTF-8 become `\\xNN` text.

    Linux returns such a name with surrogate escapes, which cannot be hashed, stored
    or printed as UTF-8.
    """
    return os.fsencode(name).decode("utf-8", "backslashreplace")


def escaped(text: str) -> str:
    """Show each character of a file name that could split or hide an output line as an escape."""
    return "".join(char if char.isprintable() else repr(char)[1:-1] for char in safe_name(text))


def _cache_prefix(source_file_id: str) -> str:
    return hashlib.sha256(source_file_id.encode("utf-8")).hexdigest()[:16]


def cache_name(source_file_id: str, suffix: str) -> str:
    """Untrusted names never become path parts: the cache file is named by a hash."""
    check_name(suffix)
    return _cache_prefix(source_file_id) + suffix


def _removed(conn: sqlite3.Connection, config: Config, source: str, key: str, listings: dict) -> bool:
    return conn.execute(
        "SELECT 1 FROM removed_meetings WHERE source_digest = ?", (file_key(config, source, key, listings),)
    ).fetchone() is not None


def write_cache(path: Path, content: bytes) -> None:
    """Write atomically so an interrupted sync never leaves a partial cache file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as staged:
            temp = Path(staged.name)
            staged.write(content)
        os.replace(temp, path)
        temp = None
    finally:
        if temp is not None:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                # Keep the original write or replace error if cleanup also fails.
                pass


def same_folder(a: Path, b: Path) -> bool:
    """True when both paths name one folder on disk, even through a link or a case change."""
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def walk_folder(root: Path, *, exclude: Collection[Path] = ()) -> FolderListing:
    """List a folder recursively without following symlinks (SRC-001).

    Each entry is (relative POSIX label, path); path None means the entry is skipped.
    A folder that is one of `exclude` (the data folder and its cache) is skipped and
    not entered, so the cache is never synced into itself.
    """
    listing = FolderListing([])

    def visit(directory: Path, prefix: str) -> None:
        with os.scandir(directory) as scanned:
            children = list(scanned)
        for entry in children:
            label = prefix + safe_name(entry.name)
            if entry.is_symlink():
                listing.entries.append((label, None))
            elif entry.name.startswith("."):
                is_dir = entry.is_dir(follow_symlinks=False)
                listing.entries.append((label + "/" if is_dir else label, None))
            elif entry.is_dir(follow_symlinks=False):
                try:
                    check_name(entry.name)
                except PathError:
                    listing.entries.append((label + "/", None))
                    continue
                if any(same_folder(Path(entry.path), folder) for folder in exclude):
                    listing.entries.append((label + "/", None))
                    continue
                try:
                    visit(Path(entry.path), label + "/")
                except OSError as exc:
                    listing.complete = False
                    listing.problems.append(Diagnostic("cannot read folder {}: {}", label, exc.strerror))
            elif entry.is_file(follow_symlinks=False):
                listing.entries.append((label, Path(entry.path)))
            else:
                listing.entries.append((label, None))

    try:
        if not root.is_dir():
            raise NotADirectoryError(root)
        visit(root, "")
    except OSError:
        raise SourceError(Diagnostic("folder {} is not a readable directory", root)) from None
    listing.entries.sort(key=lambda item: item[0])
    return listing


def record_entry(
    conn: sqlite3.Connection,
    data_dir: Path,
    *,
    source: str,
    key: str,
    name: str,
    content: bytes,
    modified_time: str | None,
    origin: str,
    format: str | None,
    cache_suffix: str,
    created_time: str | None = None,
    strip_suffix: bool = True,
    source_path: str | None = None,
    is_doc_export: bool | None = None,
    restores: Collection[bytes] = (),
) -> tuple[str, str]:
    """Copy one file into the cache and record it; return (status, meeting id).

    `source_path` is the file's path inside its source, read by `folder` rules (D-07).
    Every write sets it, so the path follows a Drive move with unchanged content. An
    upload passes none and keeps NULL. `restores` holds the digests of a file that the
    user named: its removal records go in the same transaction (STO-004).
    """
    check_name(source)
    if is_doc_export is not None:
        check_name(key)
    digest = hashlib.sha256(content).hexdigest()
    target = (PurePosixPath("cache") / source / cache_name(key, cache_suffix)).as_posix()
    destination = cache_path(data_dir, source, target)
    now = now_utc()
    written = stale = previous = None
    row = None
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute(
            "SELECT * FROM files WHERE source = ? AND source_file_id = ?", (source, key)
        ).fetchone()
        if row is not None:
            check_name(row["meeting_id"])
            if row["cache_path"] is not None:
                cache_path(data_dir, source, row["cache_path"])
        for restored in restores:
            conn.execute("DELETE FROM removed_meetings WHERE source_digest = ?", (restored,))
        # A refused return can retain a removed file's digest without a cache copy.
        has_copy = row is not None and row["status"] != "removed" and row["cache_path"] is not None
        if has_copy and row["sha256"] == digest:
            status, meeting_id = "unchanged", row["meeting_id"]
            stored_path = row["cache_path"]
            if stored_path != target or not destination.is_file():
                # The cache name follows the suffix (a Drive rename from .vtt to .srt),
                # and a cache copy deleted outside mnv is written again.
                write_cache(destination, content)
                stale = stored_path if stored_path != target else None
                written, stored_path = target, target
            conn.execute(
                "UPDATE files SET name = ?, modified_time = ?, last_sync = ?, status = ?,"
                " format = ?, created_time = ?, cache_path = ?, source_path = ?"
                " WHERE source = ? AND source_file_id = ?",
                (
                    name, modified_time, now, status, format, created_time, stored_path,
                    source_path, source, key,
                ),
            )
        else:
            if row is None:
                status = "new"
                meeting_id = assign_meeting_id(conn, source, key, name, strip_suffix=strip_suffix)
            else:
                status = "changed" if has_copy else "new"
                meeting_id = row["meeting_id"]
                if row["cache_path"] not in (None, target):
                    stale = row["cache_path"]
                elif row["cache_path"] == target:
                    # The committed copy is overwritten: keep it to put back on failure.
                    with suppress(OSError):
                        previous = destination.read_bytes()
            write_cache(destination, content)
            written = target
            if row is None:
                conn.execute(
                    "INSERT INTO files (source, source_file_id, name, modified_time, size,"
                    " sha256, first_sync, last_sync, status, meeting_id, origin, format,"
                    " cache_path, created_time, source_path)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        source, key, name, modified_time, len(content), digest, now, now,
                        status, meeting_id, origin, format, target, created_time, source_path,
                    ),
                )
            else:
                conn.execute(
                    "UPDATE files SET name = ?, modified_time = ?, size = ?, sha256 = ?,"
                    " last_sync = ?, status = ?, format = ?, cache_path = ?, created_time = ?,"
                    " source_path = ? WHERE source = ? AND source_file_id = ?",
                    (
                        name, modified_time, len(content), digest, now, status, format,
                        target, created_time, source_path, source, key,
                    ),
                )
        if is_doc_export is None:
            # A non-Drive source can reuse a previously synced file identity.
            conn.execute(
                "DELETE FROM drive_file_provenance WHERE source = ? AND source_file_id = ?",
                (source, key),
            )
        else:
            # Only the first observation can identify content from before provenance
            # tracking. Later syncs must not mark newer content as legacy.
            conn.execute(
                "INSERT INTO drive_file_provenance"
                " (source, source_file_id, is_doc_export, legacy_sha256, legacy_created_time)"
                " VALUES (?, ?, ?, ?, ?) ON CONFLICT (source, source_file_id)"
                " DO UPDATE SET is_doc_export = excluded.is_doc_export",
                (
                    source, key, is_doc_export,
                    row["sha256"] if row is not None else None,
                    row["created_time"] if row is not None else None,
                ),
            )
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        if written is not None and previous is not None:
            # The committed row points at this copy, so it gets its old bytes back.
            with suppress(OSError):
                write_cache(cache_path(data_dir, source, written), previous)
        elif written is not None and (row is None or row["cache_path"] != written):
            # A cache file that no committed row points at is removed again.
            cache_path(data_dir, source, written).unlink(missing_ok=True)
        raise
    if stale is not None:
        # The row is committed: a copy left behind must not turn it into an error.
        with suppress(OSError):
            cache_path(data_dir, source, stale).unlink(missing_ok=True)
    return status, meeting_id


def _record(
    conn: sqlite3.Connection,
    data_dir: Path,
    result: SyncResult,
    *,
    source: str,
    key: str,
    label: str,
    summary: str,
    **fields,
) -> None:
    """Record one file and add its status line, then its `parsed` line (SRC-009).

    A write failure is that file's error line, with no `parsed` line.
    """
    try:
        status, meeting_id = record_entry(conn, data_dir, source=source, key=key, **fields)
    except RECORD_ERRORS as exc:
        result.lines.append(format_line("error", source, label, _write_reason(exc)))
        with suppress(sqlite3.Error):
            _mark_error(conn, source, key)
        return
    result.lines.append(format_line(status, source, label, meeting_id))
    result.lines.append(format_line("parsed", source, label, summary))


def _write_reason(exc: BaseException) -> str:
    if isinstance(exc, OSError):
        return exc.strerror or Diagnostic("cannot write")
    if isinstance(exc, UnicodeError):
        return Diagnostic("cannot record")
    if len(exc.args) == 1 and isinstance(exc.args[0], Diagnostic):
        return exc.args[0]
    return " ".join(str(exc).split()) or Diagnostic("cannot record")


def _modified_time(path: Path) -> str:
    mtime = path.stat().st_mtime
    return datetime.fromtimestamp(mtime, UTC).isoformat(timespec="seconds")


def _mark_error(conn: sqlite3.Connection, source: str, key: str) -> None:
    """A file that exists but cannot be read keeps its sha256, cache copy and id."""
    conn.execute(
        "UPDATE files SET status = 'error', last_sync = ?"
        " WHERE source = ? AND source_file_id = ? AND status != 'removed'",
        (now_utc(), source, key),
    )


def _remove_missing(
    conn: sqlite3.Connection,
    data_dir: Path,
    source: str,
    present: set[str],
    *,
    label_column: str = "source_file_id",
) -> list[str]:
    """Mark synced rows whose file is gone `removed` and delete their cache copies.

    Rows added with `mnv add` (origin 'add') are never touched here. The printed
    label is the `label_column` value: the key for folders, the name for Drive.
    """
    rows = conn.execute(
        "SELECT source_file_id, name, meeting_id, cache_path FROM files"
        " WHERE source = ? AND origin = 'sync' AND status != 'removed'",
        (source,),
    ).fetchall()
    lines = []
    for row in sorted(rows, key=lambda row: row["source_file_id"]):
        key = row["source_file_id"]
        if key in present:
            continue
        # The copy goes first: if that fails, the row stays and the next sync retries.
        try:
            check_name(row["meeting_id"])
            if row["cache_path"] is not None:
                cache_path(data_dir, source, row["cache_path"]).unlink(missing_ok=True)
            conn.execute(
                "UPDATE files SET status = 'removed', last_sync = ?, cache_path = NULL"
                " WHERE source = ? AND source_file_id = ?",
                (now_utc(), source, key),
            )
        except (OSError, sqlite3.Error, PathError) as exc:
            lines.append(format_line("error", source, row[label_column], _write_reason(exc)))
            continue
        lines.append(format_line("removed", source, row[label_column], row["meeting_id"]))
    return lines


def _refuse(
    conn: sqlite3.Connection, result: SyncResult, source: str, key: str, label: str,
    name: str, error: ReaderRefusal, *, strip_suffix: bool = True,
) -> None:
    now = now_utc()
    conn.execute("BEGIN IMMEDIATE")
    try:
        updated = conn.execute(
            "UPDATE files SET status = 'refused', last_sync = ? WHERE source = ? AND source_file_id = ?",
            (now, source, key),
        )
        if not updated.rowcount:
            meeting_id = assign_meeting_id(conn, source, key, name, strip_suffix=strip_suffix)
            conn.execute(
                "INSERT INTO files (source, source_file_id, name, size, sha256, first_sync,"
                " last_sync, status, meeting_id, origin, source_path)"
                " VALUES (?, ?, ?, 0, '', ?, ?, 'refused', ?, 'sync', ?)",
                (source, key, name, now, now, meeting_id, label),
            )
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    result.lines.append(format_line("refused", source, label))
    result.refusals.append(Diagnostic("source {}: {}: {}", source, label, error.args[0]))


def _sync_folder(
    conn: sqlite3.Connection, config: Config, source: SourceConfig, result: SyncResult, limits: Limits
) -> None:
    name = source.name
    data_dir = config.data_dir
    data = data_dir.resolve()
    try:
        root = Path(source.path).resolve()
    except (OSError, RuntimeError):
        # Python 3.11 and 3.12 raise RuntimeError for a symlink loop.
        result.errors.append(Diagnostic("source {}: folder {} is not a readable directory", name, source.path))
        return
    caches = cache_roots(config)
    # Compare folders by identity, not by text: a link or a case-insensitive disk
    # can give one folder two different paths.
    if same_folder(root, data) or in_cache(Path(source.path), caches):
        # The cache would be synced into itself, under new keys on every run.
        # A folder beside the cache (such as <data_dir>/raw) is read as usual.
        result.errors.append(Diagnostic("source {}: folder {} lies inside data_dir", name, source.path))
        return
    child(data, "cache", name)
    try:
        listing = walk_folder(Path(source.path), exclude={data, *caches})
    except SourceError as exc:
        result.errors.append(Diagnostic("source {}: {}", name, exc))
        return

    # Accepted keys still in the source, including files that failed to read.
    present: set[str] = set()
    listings = {}
    for label, path in listing.entries:
        part = label.rstrip("/").rsplit("/", 1)[-1]
        if path is None or not accepted(part, source.suffixes):
            result.lines.append(format_line("skipped", name, label))
            continue
        present.add(label)
        if _removed(conn, config, name, label, listings):
            result.lines.append(format_line("removed", name, label))
            continue
        try:
            check_name(path.name)
            content = read_bytes(contained(root, path), limits)
            modified_time = _modified_time(path)
        except PathError:
            result.lines.append(format_line("skipped", name, label))
            continue
        except ReaderRefusal as exc:
            _refuse(conn, result, name, label, label, part, exc)
            continue
        except OSError as exc:
            result.lines.append(format_line("error", name, label, exc.strerror or Diagnostic("cannot read")))
            with suppress(sqlite3.Error):
                _mark_error(conn, name, label)
            continue
        try:
            # Read in memory before anything is written: a file the reader cannot
            # read gets no cache copy and no new row (SRC-009). Its name is passed
            # so that a `.docx` file is detected by name (SRC-005).
            summary = parse_summary(content, filename=part, format=source.format, limits=limits)
        except ReaderRefusal as exc:
            _refuse(conn, result, name, label, label, part, exc)
            continue
        except ValueError as exc:
            result.lines.append(format_line("error", name, label, parse_error_reason(exc)))
            with suppress(sqlite3.Error):
                # An existing row keeps its sha256, cache copy and meeting id.
                _mark_error(conn, name, label)
            continue
        _record(
            conn,
            data_dir,
            result,
            source=name,
            key=label,
            label=label,
            summary=summary,
            name=part,
            content=content,
            modified_time=modified_time,
            origin="sync",
            format=source.format,
            cache_suffix=PurePosixPath(label).suffix,
            source_path=label,
        )

    if not listing.complete:
        # A partial listing must never wipe rows: report it and remove nothing.
        result.errors.extend(Diagnostic("source {}: {}", name, problem) for problem in listing.problems)
        return
    result.lines.extend(_remove_missing(conn, data_dir, name, present))


def _sync_drive(
    conn: sqlite3.Connection, config: Config, source: SourceConfig, result: SyncResult, limits: Limits
) -> None:
    """Sync a `gdrive` source; the Drive file id is the source file id (SRC-001, SRC-004)."""
    name = source.name
    data_dir = config.data_dir
    variable = source.credentials_env
    credentials_path = os.environ.get(variable) if variable else None
    if not credentials_path:
        result.errors.append(Diagnostic("source {}: environment variable {} is not set", name, variable))
        return
    try:
        service = gdrive.open_drive(credentials_path)
        listing = gdrive.list_tree(service, source.folder_ids)
    except gdrive.DriveError as exc:
        result.errors.append(Diagnostic("source {}: {}", name, exc))
        return

    # Accepted Drive ids still listed, including files that failed to download.
    present: set[str] = set()
    listings = {}
    for item in sorted(listing.files, key=lambda item: (item.label, item.id)):
        try:
            check_name(item.id)
        except PathError as exc:
            present.add(item.id)
            result.lines.append(format_line("error", name, item.label, str(exc)))
            continue
        is_doc_export = item.mime_type == gdrive.DOC_MIME
        suffix = name_suffix(item.name)
        if item.name.startswith("."):
            accept = False
        elif is_doc_export:
            # A Doc has no suffix: `Q3 plan v2.1` keeps `.1` in its meeting id.
            accept, cache_suffix, strip_suffix = True, ".txt", False
        elif item.mime_type.startswith(gdrive.APPS_PREFIX):
            # Shortcuts, folders, Sheets and every other Google type.
            accept = False
        else:
            accept = accepted(item.name, source.suffixes)
            cache_suffix, strip_suffix = suffix, True
        if not accept:
            result.lines.append(format_line("skipped", name, item.label))
            continue
        present.add(item.id)
        if _removed(conn, config, name, item.id, listings):
            result.lines.append(format_line("removed", name, item.label))
            continue
        try:
            content = gdrive.fetch(service, item, limits)
        except ReaderRefusal as exc:
            _refuse(conn, result, name, item.id, item.label, item.name, exc, strip_suffix=strip_suffix)
            continue
        except gdrive.DriveError as exc:
            result.lines.append(format_line("error", name, item.label, exc.args[0]))
            with suppress(sqlite3.Error):
                _mark_error(conn, name, item.id)
            continue
        try:
            # A Doc export is plain text, never a DOCX package: its title (which may
            # end in `.docx`) must not choose the reader. Other files pass their name.
            summary = parse_summary(
                content,
                filename=None if is_doc_export else item.name,
                format=source.format,
                limits=limits,
            )
        except ReaderRefusal as exc:
            _refuse(conn, result, name, item.id, item.label, item.name, exc, strip_suffix=strip_suffix)
            continue
        except ValueError as exc:
            result.lines.append(format_line("error", name, item.label, parse_error_reason(exc)))
            with suppress(sqlite3.Error):
                # An existing row keeps its sha256, cache copy and meeting id.
                _mark_error(conn, name, item.id)
            continue
        _record(
            conn,
            data_dir,
            result,
            source=name,
            key=item.id,
            label=item.label,
            summary=summary,
            name=item.name,
            content=content,
            modified_time=item.modified_time,
            created_time=item.created_time,
            origin="sync",
            format=source.format,
            cache_suffix=cache_suffix,
            strip_suffix=strip_suffix,
            source_path=item.label,
            is_doc_export=is_doc_export,
        )

    if not listing.complete:
        # A failed page or an incomplete search must never wipe rows.
        result.errors.extend(Diagnostic("source {}: {}", name, problem) for problem in listing.problems)
        return
    # Drive ids are not readable, so a removed row is reported by its stored name.
    result.lines.extend(_remove_missing(conn, data_dir, name, present, label_column="name"))


def sync(config: Config, selected: str | None = None) -> SyncResult:
    """Sync one source, or every configured source in name order (SRC-003)."""
    result = SyncResult()
    names = [selected] if selected is not None else sorted(config.sources)
    conn = open_manifest(config.data_dir)
    with writer_lock(config.data_dir), closing(conn):
        for name in names:
            source = config.sources[name]
            try:
                if source.type == "gdrive":
                    child(config.data_dir, "cache", name)
                    _sync_drive(conn, config, source, result, config.limits)
                else:
                    _sync_folder(conn, config, source, result, config.limits)
            except RECORD_ERRORS as exc:
                # The lines gathered so far are kept, and the other sources still sync.
                result.errors.append(Diagnostic("source {}: {}", name, _write_reason(exc)))
    return result
