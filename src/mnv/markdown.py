"""Separate Markdown metadata and headings from transcript text."""

import datetime
import re
from collections.abc import Callable

import yaml

_HEADING = re.compile(r"#{1,6}(?:[ \t]|$)")
_UNDERLINE = re.compile(r"(?:=+|-+)")
_LIST_OR_QUOTE = re.compile(r">|(?:[-+*]|[0-9]{1,9}[.)])(?:[ \t]|$)")


def front_matter(
    text: str, is_speaker: Callable[[str], bool]
) -> tuple[str | None, datetime.date | None, int]:
    """Return overrides and the number of physical lines occupied by the block."""
    lines = re.split(r"\r\n|\r|\n", text)
    if lines[0].rstrip() != "---":
        return None, None, 0
    for end, line in enumerate(lines[1:], 1):
        if line.rstrip() in ("---", "..."):
            break
    else:
        return None, None, 0

    # A blank after the opening rule can introduce a Markdown paragraph.
    starts_with_blank = not lines[1].strip()
    # YAML treats Markdown headings as comments. Check the first line it would read.
    first = next(
        (
            line.strip(" \t")
            for line in lines[1:end]
            if line.strip() and not line.lstrip().startswith("#")
        ),
        "",
    )
    try:
        data = yaml.safe_load("\n".join(lines[1:end]))
        if data is None:
            data = {}
        if not isinstance(data, dict) and starts_with_blank:
            return None, None, 0
        if not isinstance(data, dict):
            raise TypeError
        # YAML can convert spoken replies such as "yes" and "42" to other scalars.
        speaker_block = is_speaker(first) and all(
            isinstance(key, str)
            and not key.islower()
            and not isinstance(value, (dict, list, set))
            for key, value in data.items()
        )
        if not data.keys() & {"title", "date"} and speaker_block:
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
    except yaml.YAMLError:
        # Speech between thematic breaks can contain colons that YAML rejects.
        if starts_with_blank and is_speaker(first) and not any(
            re.match(r"\s*(?:title|date)\s*:", line) for line in lines[1:end]
        ):
            return None, None, 0
        raise ValueError("invalid Markdown front matter") from None
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError("invalid Markdown front matter") from None
    return title, day, end + 1


def separate_headings(
    lines: list[tuple[int, str]], is_speaker: Callable[[str], bool]
) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    headings = []
    body = []
    for number, line in lines:
        if _HEADING.match(line):
            headings.append((number, line))
        elif _UNDERLINE.fullmatch(line) and body and body[-1][0] == number - 1:
            # Find the entire Markdown block before interpreting its underline.
            start = len(body) - 1
            while start and body[start - 1][0] == body[start][0] - 1:
                start -= 1
            # Setext underlines require a paragraph. A thematic break after a
            # list or quote must not remove its text from the transcript.
            if any(_LIST_OR_QUOTE.match(part) for _, part in body[start:]):
                continue
            # Preserve the opening speaker block between two thematic breaks.
            if (
                line == "---"
                and lines[0] == (1, "---")
                and body[start] == lines[1]
                and is_speaker(body[start][1])
            ):
                continue
            title = " ".join(part for _, part in body[start:])
            headings.append((body[start][0], f"# {title}"))
            del body[start:]
        elif line == "---":
            continue
        else:
            body.append((number, line))
    return headings, body
