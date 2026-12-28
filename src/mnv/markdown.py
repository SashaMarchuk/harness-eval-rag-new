"""Separate Markdown metadata and headings from transcript text."""

import datetime
import re
from collections.abc import Callable

import yaml
from markdown_it import MarkdownIt

from mnv.diagnostics import Diagnostic

LONE_SURROGATE_RE = re.compile("[\ud800-\udfff]")


def _parser() -> MarkdownIt:
    # Bracketed speaker labels have the same syntax as link definitions. Only blocks are used,
    # and inline parsing takes seconds on a few hundred kilobytes of brackets.
    return MarkdownIt("commonmark").disable(["reference", "inline"])


def _load_yaml(text: str) -> object:
    try:
        return yaml.safe_load(text)
    except (AttributeError, IndexError, KeyError) as error:
        # PyYAML leaks these for a tag that does not fit its value, such as "!!bool maybe".
        raise yaml.YAMLError("invalid tagged value") from error


def front_matter(
    text: str, is_speaker: Callable[[str], bool]
) -> tuple[str | None, datetime.date | None, int, int | None]:
    """Return overrides, consumed lines and the closing rule of a speaker block."""
    lines = re.split(r"\r\n|\r|\n", text)
    if lines[0].rstrip() != "---":
        return None, None, 0, None
    for end, line in enumerate(lines[1:], 1):
        if line.rstrip() in ("---", "..."):
            break
    else:
        return None, None, 0, None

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
    # Only inspect the candidate prefix. A fence spanning the closing rule
    # makes that rule literal unless explicit metadata preceded the fence.
    for token in _parser().parse("\n".join(lines[:end + 1])):
        if token.type == "fence" and token.map and token.map[1] > end:
            if not any(
                re.match(r"\s*(?:title|date)\s*:", line) for line in lines[1:token.map[0]]
            ):
                return None, None, 0, None
            break
    try:
        data = _load_yaml("\n".join(lines[1:end]))
        if data is None:
            data = {}
        if not isinstance(data, dict) and starts_with_blank:
            return None, None, 0, None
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
            return None, None, 0, end
        title = data.get("title")
        if title is not None:
            if not isinstance(title, str) or not title.strip():
                raise ValueError
            # A YAML escape can hold half of a surrogate pair, which cannot be stored as UTF-8.
            title = LONE_SURROGATE_RE.sub("\ufffd", title.strip())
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
            return None, None, 0, end
        raise ValueError(Diagnostic("invalid Markdown front matter")) from None
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError(Diagnostic("invalid Markdown front matter")) from None
    return title, day, end + 1, None


def separate_headings(
    text: str, offset: int, speaker_rule: int | None
) -> tuple[list[tuple[int, str]], list[tuple[int, str]], set[int]]:
    """Keep source spelling and physical lines, including nested list and quote markers."""
    lines = re.split(r"\r\n|\r|\n", text)[offset:]
    parser = _parser()
    tokens = parser.parse("\n".join(lines))
    headings = []
    body = []
    literal_lines = set()
    for index, token in enumerate(tokens):
        if token.map is None:
            continue
        start, end = token.map
        # At this depth CommonMark skips the container's contents without an error.
        if token.type in ("blockquote_open", "list_item_open") and (
            token.level + 1 >= parser.options.maxNesting
        ):
            raise ValueError(Diagnostic("Markdown nesting too deep at line {}, reduce nesting", offset + start + 1))
        if token.type == "heading_open":
            # The opening speaker block between rules also resembles a Setext heading.
            if end - 1 == speaker_rule and lines[end - 1].rstrip() == "---":
                end -= 1
            else:
                title = tokens[index + 1].content.replace("\n", " ")
                headings.append((offset + start + 1, f"# {title}"))
                continue
        elif token.type == "fence":
            start += 1
            # CommonMark normalizes CRLF and CR to LF. Unicode separators stay literal.
            end = start + token.content.count("\n")
            if token.content and not token.content.endswith("\n"):
                end += 1
        elif token.type not in ("paragraph_open", "code_block", "html_block"):
            continue
        for number in range(start, end):
            line = lines[number].strip(" \t")
            if line:
                physical_line = offset + number + 1
                body.append((physical_line, line))
                if token.type in ("fence", "code_block"):
                    literal_lines.add(physical_line)
    return headings, body, literal_lines
