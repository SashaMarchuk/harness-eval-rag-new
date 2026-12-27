"""Separate Markdown metadata and headings from transcript text."""

import datetime
import re

import yaml

_HEADING = re.compile(r"#{1,6}(?:[ \t]|$)")
_UNDERLINE = re.compile(r"(?:=+|-+)")


def front_matter(text: str) -> tuple[str | None, datetime.date | None, int]:
    """Return overrides and the number of physical lines occupied by the block."""
    lines = re.split(r"\r\n|\r|\n", text)
    if lines[0].rstrip() != "---":
        return None, None, 0
    for end, line in enumerate(lines[1:], 1):
        if line.rstrip() in ("---", "..."):
            break
    else:
        return None, None, 0

    try:
        data = yaml.safe_load("\n".join(lines[1:end]))
        if data is None:
            data = {}
        if not isinstance(data, dict):
            raise TypeError
        # A blank after an opening rule can introduce the body between separators.
        if not lines[1].strip() and not data.keys() & {"title", "date"}:
            return None, None, 0
        title = data.get("title")
        if title is not None:
            if not isinstance(title, str) or not title.strip():
                raise ValueError
            title = title.strip()
        day = data.get("date")
        if isinstance(day, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            day = datetime.date.fromisoformat(day)
        if day is not None and type(day) is not datetime.date:
            raise ValueError
    except (yaml.YAMLError, TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError("invalid Markdown front matter") from None
    return title, day, end + 1


def separate_headings(
    lines: list[tuple[int, str]],
) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    headings = []
    body = []
    for number, line in lines:
        if _HEADING.match(line):
            headings.append((number, line))
        elif _UNDERLINE.fullmatch(line) and body and body[-1][0] == number - 1:
            previous, title = body.pop()
            headings.append((previous, f"# {title}"))
        elif line == "---":
            continue
        else:
            body.append((number, line))
    return headings, body
