"""Keep derived paths inside the folder selected by the local user."""

import os
import re
import unicodedata
from pathlib import Path

# Match whole dot components so literal escapes in IDs like demo%2e survive.
_DOT_COMPONENT = re.compile(r"(?:\.|%(?:25)*2e){1,2}", re.IGNORECASE)
_ESCAPED = re.compile(r"%(?:25)*(?:2f|5c|00)", re.IGNORECASE)


# A temporary file with this prefix belongs to the tool, so a removal can delete it.
TEMP_PREFIX = ".mnv-tmp-"


class PathError(ValueError):
    """A derived name or destination is unsafe."""


def check_name(value: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or _DOT_COMPONENT.fullmatch(value)
        or any(char in value for char in "/\\\0")
        or re.match(r"^[a-zA-Z](?::|%(?:25)*3[aA])", value)
        or _ESCAPED.search(value)
    ):
        raise PathError("invalid path component")
    return value


def _fold(name: str) -> str:
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", name).casefold())


def _same_file(stat: os.stat_result, path: Path) -> bool:
    try:
        return os.path.samestat(stat, os.lstat(path))
    except OSError:
        # An entry that disappeared says nothing about the others.
        return False


def _disk_name(folder: Path, name: str, listings: dict[Path, dict[str, str]]) -> str:
    """Spell a name as its folder lists it, also when the file system ignores case or Unicode form."""
    try:
        if folder not in listings:
            listings[folder] = {entry: entry for entry in os.listdir(folder)}
        names = listings[folder]
        if name in names:
            return names[name]
        # Do not follow links here: a link and its target are two entries.
        wanted = os.lstat(folder / name)
    except OSError:
        return name
    # Hard links are also the same file, so prefer the entry that reads like the typed name.
    entries = sorted(set(names.values()))
    folded = _fold(name)
    alike = [entry for entry in entries if _fold(entry) == folded]
    for entry in (*alike, *entries):
        if _same_file(wanted, folder / entry):
            names[name] = entry
            return entry
    return name


def source_path(path: Path, listings: dict[Path, dict[str, str]] | None = None) -> Path:
    """Identify a source by its real folder and its own name, so a file link stays a second source.

    Every component has the spelling on disk. Calls of one batch can share `listings`.
    """
    listings = {} if listings is None else listings
    parent = path.parent.resolve()
    result = Path(parent.anchor)
    for name in (*parent.parts[1:], path.name):
        result /= _disk_name(result, name, listings)
    return result


def contained(root: Path, path: Path) -> Path:
    """Check the target but keep the original name for labels and atomic replacement."""
    try:
        if path.resolve().is_relative_to(root.resolve()):
            return path
    except (OSError, RuntimeError, ValueError):
        pass
    raise PathError("path outside allowed folder")


def child(root: Path, *names: str) -> Path:
    """Check each boundary, including intermediate links, before using its children."""
    try:
        parent = root.resolve()
        for name in names:
            root = root / check_name(name)
            target = root.resolve()
            if target == parent or not target.is_relative_to(parent):
                raise PathError("path outside allowed folder")
            parent = target
        return root
    except (OSError, RuntimeError):
        raise PathError("cannot resolve path") from None


def database_path(root: Path, name: str, *suffixes: str) -> Path:
    """Check sidecars beside both the database name and its resolved target."""
    path = child(root, name)
    try:
        target = path.resolve()
    except (OSError, RuntimeError):
        raise PathError("cannot resolve database path") from None
    for suffix in suffixes:
        child(root, name + suffix)
        if target != path:
            contained(root, target.with_name(target.name + suffix))
    return path


def cache_path(data_dir: Path, source: str, relative: str) -> Path:
    """A manifest may only refer to one file in its own source cache."""
    if not isinstance(relative, str):
        raise PathError("invalid cache path")
    parts = relative.split("/")
    if len(parts) != 3 or parts[:2] != ["cache", source]:
        raise PathError("invalid cache path")
    return child(data_dir, *parts)
