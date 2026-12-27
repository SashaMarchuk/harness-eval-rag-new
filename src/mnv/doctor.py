"""Offline checks for configured sources."""

from collections.abc import Iterator
from pathlib import Path

from mnv.config import Config
from mnv.sources import SourceError, accepted, walk_folder


def markdown_notices(config: Config) -> Iterator[str]:
    data = config.data_dir.resolve()
    for source in config.sources.values():
        if source.type != "folder" or not source.path or ".md" in source.suffixes:
            continue
        try:
            listing = walk_folder(Path(source.path), exclude=(data, data / "cache"))
        except SourceError:
            continue
        if any(path and accepted(path.name, (".md",)) for _, path in listing.entries):
            yield f"info: {source.name}: add .md to suffixes to read Markdown files"
