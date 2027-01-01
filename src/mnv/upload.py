"""`mnv add`: register one transcript file as a folder source would (SRC-004, SRC-005, SRC-009).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md

The file goes through the same accepted rule (SRC-002), cache, manifest and meeting id
rule as a synced file. Its source file id is its own name in its resolved folder; its
meeting id comes from the file name. Naming a removed file restores it (STO-004). Rows get origin 'add', so no sync ever marks them removed.
The input file is only read, never written.
"""

import os
import stat
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from mnv.build import clear_removals, reachable_stores
from mnv.config import DEFAULT_SUFFIXES, SOURCE_NAME, Config
from mnv.diagnostics import Diagnostic
from mnv.ingest import read_bytes
from mnv.manifest import named_digests, open_manifest, writer_lock
from mnv.path_checks import source_path
from mnv.removal_ids import id_key
from mnv.sources import (
    SourceError,
    accepted,
    cache_roots,
    check_input,
    format_line,
    parse_error_reason,
    parse_summary,
    record_entry,
    safe_name,
)

UPLOAD_SOURCE = "upload"


def add_file(
    config: Config, path: Path, *, source: str = UPLOAD_SOURCE, format: str | None = None,
    warnings: list[str] | None = None,
) -> list[str]:
    """Copy one file into the cache, record it and return its status line and `parsed` line.

    `format` names the reader (SRC-005); without it the SRC-005 order chooses. Every check,
    including the read of the file by its reader (SRC-009), runs before the manifest is
    opened, so a refused file creates nothing.
    """
    label = safe_name(str(path))
    try:
        # This path is the source file id: it is hashed, stored and printed.
        key = str(source_path(path))
        key.encode("utf-8")
        check_input(path, cache_roots(config))
    except UnicodeEncodeError:
        raise SourceError(Diagnostic("{}: the path is not valid UTF-8", label)) from None
    except (OSError, RuntimeError):
        # Python 3.11 and 3.12 raise RuntimeError for a symlink loop.
        raise SourceError(Diagnostic("{}: not a regular file", label)) from None
    if not SOURCE_NAME.fullmatch(source):
        raise SourceError(Diagnostic("invalid source name {}", source))
    if source in config.sources:
        raise SourceError(Diagnostic("source {} is configured in sources; use another --source name", source))
    try:
        info = os.stat(path)
    except OSError:
        raise SourceError(Diagnostic("{}: not a regular file", label)) from None
    if not stat.S_ISREG(info.st_mode):
        raise SourceError(Diagnostic("{}: not a regular file", label))
    if not accepted(path.name, DEFAULT_SUFFIXES):
        raise SourceError(
            Diagnostic('{}: not an accepted file (a name must not start with "." and its suffix must be one of {})', label, Diagnostic(', '.join(DEFAULT_SUFFIXES)))
        )
    try:
        content = read_bytes(path, config.limits)
    except OSError as exc:
        raise SourceError(Diagnostic("cannot read {}: {}", label, exc.strerror or Diagnostic("read failed"))) from None
    try:
        summary = parse_summary(content, filename=path.name, format=format, limits=config.limits)
    except ValueError as exc:
        raise SourceError(Diagnostic("cannot read {}: {}", label, parse_error_reason(exc))) from None
    modified_time = datetime.fromtimestamp(info.st_mtime, UTC).isoformat(timespec="seconds")

    with closing(open_manifest(config.data_dir)) as conn, writer_lock(config.data_dir):
        named = named_digests(config, [path])
        stores, unread = reachable_stores(config)
        status, meeting_id = record_entry(
            conn,
            config.data_dir,
            source=source,
            key=key,
            name=path.name,
            content=content,
            modified_time=modified_time,
            origin="add",
            format=format,
            cache_suffix=PurePosixPath(path.name).suffix,
            restores=named,
        )
    clear_removals(config, {*named, id_key(meeting_id)}, stores)
    if warnings is not None:
        warnings.extend(unread)
    # Separate lines: the CLI redacts secrets line by line.
    return [format_line(status, source, key, meeting_id), format_line("parsed", source, key, summary)]
