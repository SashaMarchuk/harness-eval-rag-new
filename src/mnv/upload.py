"""`mnv add`: register one transcript file as a folder source would (SRC-004, SRC-005, SRC-009).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md

The file goes through the same accepted rule (SRC-002), cache, manifest and meeting id
rule as a synced file. Its source file id is its resolved absolute path; its meeting id
comes from the file name. Rows get origin 'add', so no sync ever marks them removed.
The input file is only read, never written.
"""

import os
import stat
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from mnv.config import DEFAULT_SUFFIXES, SOURCE_NAME, Config
from mnv.manifest import open_manifest
from mnv.search import strip_control_chars
from mnv.sources import (
    SourceError,
    accepted,
    format_line,
    parse_error_reason,
    parse_summary,
    record_entry,
    safe_name,
)

UPLOAD_SOURCE = "upload"


def add_file(
    config: Config, path: Path, *, source: str = UPLOAD_SOURCE, format: str | None = None
) -> list[str]:
    """Copy one file into the cache, record it and return its status line and `parsed` line.

    `format` names the reader (SRC-005); without it the SRC-005 order chooses. Every check,
    including the read of the file by its reader (SRC-009), runs before the manifest is
    opened, so a refused file creates nothing.
    """
    label = strip_control_chars(safe_name(str(path)))
    try:
        # The resolved path is the source file id: it is hashed, stored and printed.
        key = str(path.resolve())
        key.encode("utf-8")
    except UnicodeEncodeError:
        raise SourceError(f"{label}: the path is not valid UTF-8") from None
    except (OSError, RuntimeError):
        # Python 3.11 and 3.12 raise RuntimeError for a symlink loop.
        raise SourceError(f"{label}: not a regular file") from None
    if not SOURCE_NAME.fullmatch(source):
        raise SourceError(f"invalid source name {strip_control_chars(source)}")
    if source in config.sources:
        raise SourceError(f"source {source} is configured in sources; use another --source name")
    try:
        info = os.lstat(path)
    except OSError:
        raise SourceError(f"{label}: not a regular file") from None
    if not stat.S_ISREG(info.st_mode):
        raise SourceError(f"{label}: not a regular file")
    if not accepted(path.name, DEFAULT_SUFFIXES):
        raise SourceError(
            f"{label}: not an accepted file (a name must not start with \".\" and its suffix"
            f" must be one of {', '.join(DEFAULT_SUFFIXES)})"
        )
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise SourceError(f"cannot read {label}: {exc.strerror or 'read failed'}") from None
    try:
        summary = parse_summary(content, filename=path.name, format=format)
    except ValueError as exc:
        raise SourceError(f"cannot read {label}: {parse_error_reason(exc)}") from None
    modified_time = datetime.fromtimestamp(info.st_mtime, UTC).isoformat(timespec="seconds")

    with closing(open_manifest(config.data_dir)) as conn:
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
        )
    # Separate lines: the CLI redacts secrets line by line.
    return [format_line(status, source, key, meeting_id), format_line("parsed", source, key, summary)]
