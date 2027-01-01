"""Read meeting transcripts (ING-001, ING-002, SRC-005 to SRC-009).

The requirement text lives in openspec/specs/ingest/spec.md and, for the readers chosen by
parse_transcript_bytes, in openspec/changes/add-providers-and-readers/specs/sources/spec.md and
openspec/changes/add-providers-and-readers/specs/ingest/spec.md.
"""

import codecs
import datetime
import html.entities
import json
import math
import os
import re
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import NamedTuple

from mnv import markdown
from mnv.diagnostics import Diagnostic
from mnv.limits import DEFAULT_LIMITS, Limits
from mnv.path_checks import PathError, check_name, contained


class ReaderRefusal(ValueError):
    def __init__(self, key: str):
        self.key = f"limits.{key}"
        super().__init__(Diagnostic("exceeds {}", self.key))


def check_size(raw: bytes, limits: Limits) -> None:
    if len(raw) > limits.max_file_mb << 20:
        raise ReaderRefusal("max_file_mb")


def read_bytes(path: Path, limits: Limits) -> bytes:
    budget = limits.max_file_mb << 20
    raw = bytearray()
    with path.open("rb") as stream:
        while chunk := stream.read(min(65536, budget - len(raw) + 1)):
            raw.extend(chunk)
            if len(raw) > budget:
                raise ReaderRefusal("max_file_mb")
    return bytes(raw)


@dataclass(frozen=True)
class Utterance:
    # None means no speaker or no time (ING-002); display code maps it, the data keeps None.
    speaker: str | None
    start_seconds: int | None
    text: str
    end_seconds: float | None = None
    # D-02, D-14: the 1-based physical line, in the decoded file, where the utterance starts;
    # None when the source has no lines (Whisper JSON). It takes no part in equality.
    source_line: int | None = field(default=None, compare=False)
    text_original: str | None = None
    language: str | None = None


@dataclass(frozen=True)
class ParseReport:
    """SRC-009: how one file was read."""

    reader: str
    utterance_count: int
    appended_lines: tuple[int, ...]
    missing_speaker: int
    missing_time: int
    timed_share: float


@dataclass(frozen=True)
class Transcript:
    title: str | None
    utterances: list[Utterance]
    header: tuple[str, ...] = ()
    date: datetime.date | None = None
    report: ParseReport | None = None


def read_transcript(
    path: str | os.PathLike[str],
    *,
    format: str | None = None,
    meeting_id: str | None = None,
    drive_created_time: datetime.datetime | None = None,
    limits: Limits = DEFAULT_LIMITS,
) -> Transcript:
    """Read one transcript file by content through parse_transcript_bytes (SRC-005).

    Raises OSError when the file cannot be read, and the ValueError (including
    EmptyTranscriptError) of parse_transcript_bytes.
    """
    path = Path(path)
    return parse_transcript_bytes(
        read_bytes(path, limits),
        limits=limits,
        filename=path.name,
        format=format,
        meeting_id=meeting_id,
        drive_created_time=drive_created_time,
    )


# The old helpers are thin wrappers over the readers below (35-D09), so their callers keep a
# stable surface. A string read without a file name has no meeting id, so with no header line
# its title is None (35-D10).


def parse_txt(text: str, *, limits: Limits = DEFAULT_LIMITS) -> Transcript:
    """Read transcript text with the reader that SRC-005 chooses."""
    return parse_transcript_bytes(text.encode("utf-8"), limits=limits)


def read_txt(path: str | os.PathLike[str], *, limits: Limits = DEFAULT_LIMITS) -> Transcript:
    return read_transcript(path, limits=limits)


def discover_files(
    folder: Path, accepts: Callable[[Path], bool], *, skipped: list[str] | None = None,
    recursive: bool = False,
) -> list[Path]:
    """Check containment before probing files or descending into directories."""
    try:
        root = folder.resolve()
    except RuntimeError as exc:
        raise OSError("cannot resolve folder") from exc
    files = []
    pending = sorted(root.iterdir(), reverse=True)
    visited = {root}
    while pending:
        entry = pending.pop()
        accepted = accepts(entry)
        if not recursive and not accepted and not entry.is_symlink():
            continue
        try:
            check_name(entry.name)
            contained(root, entry)
            if recursive and entry.is_dir():
                if entry.name.startswith("."):
                    continue
                target = entry.resolve()
                if target in visited:
                    # Its files are already in the list, so nothing is skipped.
                    continue
                visited.add(target)
                pending.extend(sorted(entry.iterdir(), reverse=True))
                continue
        except PathError:
            if skipped is not None:
                skipped.append(entry.name)
            continue
        if accepted and entry.is_file():
            files.append(entry)
    return files


def skipped_names(skipped: list[str]) -> str:
    """Quote names so control characters cannot split the error line."""
    return ", ".join(repr(name) for name in skipped)


def read_txt_dir(directory: str | os.PathLike[str], *, limits: Limits = DEFAULT_LIMITS) -> list[tuple[Path, Transcript]]:
    """Read the top-level .txt files (lowercase suffix) of a folder, sorted by path."""
    paths = discover_files(Path(directory), lambda p: p.suffix == ".txt")
    return [(Path(directory) / path.name, read_transcript(path, limits=limits)) for path in paths]


def parse_vtt(text: str, *, limits: Limits = DEFAULT_LIMITS) -> Transcript:
    """Read text with the WebVTT reader."""
    return parse_transcript_bytes(text.encode("utf-8"), limits=limits, format="webvtt")


def read_vtt(path: str | os.PathLike[str], *, limits: Limits = DEFAULT_LIMITS) -> Transcript:
    return read_transcript(path, limits=limits)


# ---------------------------------------------------------------------------------------------
# Byte-level reader entry point (SRC-005 to SRC-009, ING-001).

# SRC-005 reader ids, in the SRC-005 choice order (35-D02).
READERS = ("docx", "whisper", "webvtt", "srt", "speaker-lines", "paragraphs")


class EmptyTranscriptError(ValueError):
    """SRC-009: a file with zero utterances is an error, not an empty meeting."""

    def __init__(self) -> None:
        super().__init__(Diagnostic("transcript contains no utterances"))


# Physical line ends: CRLF, CR or LF only. str.splitlines() would also split on U+2028, U+0085,
# form feed and others, which shifts line numbers and can cut one speaker line in two.
_LINE_BREAK_RE = re.compile(r"\r\n|\r|\n")


def check_lines(text: str, limits: Limits) -> None:
    start = 0
    for match in _LINE_BREAK_RE.finditer(text):
        if match.start() - start > limits.max_line_chars:
            raise ReaderRefusal("max_line_chars")
        start = match.end()
    if len(text) - start > limits.max_line_chars:
        raise ReaderRefusal("max_line_chars")


def _decode(raw: bytes, limits: Limits) -> str:
    text = _decode_bytes(raw)
    check_lines(text, limits)
    return text


def _decode_bytes(raw: bytes) -> str:
    """SRC-007: UTF-8 with or without BOM, or UTF-16 with BOM; anything else is strict UTF-8.

    UnicodeDecodeError (a ValueError) propagates for bytes that are not valid UTF-8.
    """
    if raw.startswith(codecs.BOM_UTF8):
        return raw.decode("utf-8-sig")
    # The UTF-32-LE BOM starts with the UTF-16-LE BOM; UTF-32 is not accepted, so such bytes
    # go to the strict UTF-8 decode below, which raises.
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)) and not raw.startswith(
        codecs.BOM_UTF32_LE
    ):
        return raw.decode("utf-16")
    return raw.decode("utf-8")


def _blank(line: str) -> bool:
    # Any Unicode whitespace is blank, so a line of NBSP or U+3000 holds no text (SRC-009).
    return not line.strip()


# SRC-006 reserved words, compared on the casefolded last word and last two words of a name.
_RESERVED = frozenset(
    {
        "note",
        "notes",
        "agenda",
        "summary",
        "action items",
        "duration",
        "date",
        "time",
        "title",
        "attendees",
        "participants",
    }
)
_SPEAKER_ID_RE = re.compile(r"SPEAKER_[0-9]+")
_CLOCK = r"[0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?"
_LEAD_MARK_RE = re.compile(rf"(?:\[({_CLOCK})\]|\(({_CLOCK})\))[ \t]*")
# Applied with fullmatch to a bracket label of at most 60 characters only.
_TRAIL_MARK_RE = re.compile(rf"(.*?)[ \t]+({_CLOCK})")
_COLON_SPACE_RE = re.compile(r":[ \t]")
# The name of a "name: text" line must end within this many characters. The bounded search
# keeps the cost linear on long lines, and a name is at most 40 characters anyway.
_NAME_SEARCH_LIMIT = 45
_MAX_LABEL = 60
# Any whitespace character except space and tab.
_OTHER_WHITESPACE_RE = re.compile(r"[^\S \t]")


def _mark_seconds(mark: str) -> int:
    # No range check: "[00:99:99] Anna: x" gives 6039, as the WebVTT reader does.
    hours, minutes, seconds = ([0] + [int(part) for part in mark.split(":")])[-3:]
    return hours * 3600 + minutes * 60 + seconds


def _name_word(word: str) -> bool:
    # A word starts with a letter or digit; later characters may also be combining marks
    # (a decomposed accent) or . ' ’ - _ (35-D05).
    return word[0].isalnum() and all(
        c.isalnum() or c in ".'’-_" or unicodedata.category(c).startswith("M") for c in word[1:]
    )


def _speaker_name(label: str) -> str | None:
    """SRC-006: SPEAKER_<digits>, or 1 to 4 words, at most 40 characters, with a letter."""
    # Whitespace other than space and tab (NBSP, U+3000) becomes a space, so " Anna" and
    # "Anna" are one speaker. Runs of spaces and tabs stay as typed (the meeting page shows them).
    name = _OTHER_WHITESPACE_RE.sub(" ", label).strip(" \t")
    if _SPEAKER_ID_RE.fullmatch(name):
        return name
    words = name.split()
    if not 1 <= len(words) <= 4 or len(name) > 40 or not any(c.isalpha() for c in name):
        return None
    if not all(_name_word(word) for word in words):
        return None
    folded = [word.casefold() for word in words]
    if folded[-1] in _RESERVED or " ".join(folded[-2:]) in _RESERVED:
        return None
    return name


def _speaker_line(line: str) -> tuple[str, int | None, str] | None:
    """SRC-006: parse one stripped line into (speaker, start, text), or None for plain text."""
    start = None
    lead = _LEAD_MARK_RE.match(line)
    if lead is not None:
        start = _mark_seconds(lead[1] or lead[2])
        line = line[lead.end() :]
    if line.startswith("["):
        label, close, rest = line[1:].partition("]")
        if not close or len(label) > _MAX_LABEL:
            return None
        if rest[:2] in (": ", ":\t"):  # [name]: text
            name, text = _speaker_name(label), rest[2:]
        elif rest[:1] in (" ", "\t") and (trail := _TRAIL_MARK_RE.fullmatch(label)):
            # [name mark] text
            start = _mark_seconds(trail[2])
            name, text = _speaker_name(trail[1]), rest
        else:
            return None
    else:  # name: text
        colon = _COLON_SPACE_RE.search(line, 0, _NAME_SEARCH_LIMIT + 1)
        if colon is None:
            return None
        name, text = _speaker_name(line[: colon.start()]), line[colon.end() :]
    text = text.strip(" \t")
    if name is None or not text:
        return None
    return name, start, text


def _numbered_lines(text: str) -> list[tuple[int, str]]:
    """Non-blank physical lines, stripped of spaces and tabs, with their 1-based numbers."""
    return [
        (number, line.strip(" \t"))
        for number, line in enumerate(_LINE_BREAK_RE.split(text), start=1)
        if not _blank(line)
    ]


def _read_speaker_lines(
    lines: list[tuple[int, str]],
    *,
    literal_lines: set[int] | None = None,
) -> tuple[list[str], list[Utterance], list[int]]:
    """SRC-006, SRC-007, SRC-008, ING-001: header lines, utterances, appended line numbers.

    Lines with no speaker line at all have no "first speaker line", so none of them is header
    (SRC-008). They are read with the paragraphs rule, so no text is lost (SRC-007).
    """
    header: list[str] = []
    utterances: list[Utterance] = []
    appended: list[int] = []
    # Joined once at the end: extending the text line by line is quadratic.
    parts: list[list[str]] = []
    for number, line in lines:
        literal = literal_lines is not None and number in literal_lines
        parsed = None if literal else _speaker_line(line)
        if parsed is not None:
            # Consecutive lines by one speaker stay separate utterances (ING-001).
            utterances.append(Utterance(*parsed, source_line=number))
            parts.append([parsed[2]])
        elif not utterances:
            header.append(line)
        else:
            # An appended line keeps the utterance's start line (D-02).
            parts[-1].append(line)
            appended.append(number)
    if not utterances:
        return _read_paragraphs(lines)
    utterances = [
        utterance if len(texts) == 1 else replace(utterance, text=" ".join(texts))
        for utterance, texts in zip(utterances, parts)
    ]
    return header, utterances, appended


def _read_paragraphs(
    numbered: list[tuple[int, str]],
    *,
    extract_title: bool = True,
) -> tuple[list[str], list[Utterance], list[int]]:
    """35-D19: a first # line is the header; each blank-line-separated block is one utterance.

    The blocks have no speaker and no time, and nothing is reported as appended.
    """
    header: list[str] = []
    if extract_title and numbered and numbered[0][1].startswith("#"):
        header.append(numbered[0][1])
        numbered = numbered[1:]
    utterances: list[Utterance] = []
    block: list[str] = []
    first_number = previous_number = None
    for number, line in numbered:
        if block and number != previous_number + 1:
            utterances.append(Utterance(None, None, " ".join(block), source_line=first_number))
            block = []
        if not block:
            first_number = number
        block.append(line)
        previous_number = number
    if block:
        utterances.append(Utterance(None, None, " ".join(block), source_line=first_number))
    return header, utterances, []


# ---------------------------------------------------------------------------------------------
# Caption readers (SRC-005, SRC-006, SRC-007, SRC-008, ING-002).

# Applied with fullmatch to a stripped line. Hours are optional and have 2 to 9 digits; minutes
# and seconds have two digits and the fraction three. Settings after the end time are ignored.
# One optional group and fixed counts keep matching linear. The hour bound keeps int() far from
# Python's digit limit for str-to-int conversion. Timestamps are not range-checked (35-D15).
_VTT_TIME = r"(?:([0-9]{2,9}):)?([0-9]{2}):([0-9]{2})\.([0-9]{3})"
_VTT_TIMING_RE = re.compile(_VTT_TIME + r"[ \t]+-->[ \t]+" + _VTT_TIME + r"(?:[ \t].*)?")

# SRT: hh:mm:ss,mmm with 1 to 9 hour digits, settings after the end ignored, no range check.
_SRT_TIME = r"([0-9]{1,9}):([0-9]{2}):([0-9]{2}),([0-9]{3})"
_SRT_TIMING_RE = re.compile(_SRT_TIME + r"[ \t]+-->[ \t]+" + _SRT_TIME + r"(?:[ \t].*)?")

# 35-D15: only known caption tags are removed; any other <...> text stays as typed. A WebVTT tag
# name is followed by a class (.x), an annotation (whitespace) or the closing >.
_VTT_TAG_RE = re.compile(
    r"</?(?:c|i|b|u|v|ruby|rt|lang)(?:[.\s][^<>]*)?>"
    r"|<(?:[0-9]{2,9}:)?[0-9]{2}:[0-9]{2}\.[0-9]{3}>"
)

# SRT does not escape <, so only bare <i>, <b>, <u> and a <font> with attribute syntax are tags;
# "<i love you>" is text (IN-02).
_SRT_TAG_RE = re.compile(r"</?(?:i|b|u)>|</font>|<font(?:\s+[A-Za-z-]+=[^<>]*)?>")

# 35-D18: complete, semicolon-terminated references only, with bounded digit and name lengths.
_REFERENCE_RE = re.compile(
    r"&(?:#([0-9]{1,7})|#[xX]([0-9A-Fa-f]{1,6})|([A-Za-z][A-Za-z0-9]{0,31}));"
)

# Applied with fullmatch to a stripped line that is not a valid timing line: time-like tokens
# around the arrow, with optional settings after them, make it a broken timing line (35-D15).
# An arrow then a full clock (no start time) is broken timing too, but only name:value cue
# settings may follow that clock: "--> 3 people left" and "--> 00:02.000 then Bob left" stay prose.
_BROKEN_TIMING_RE = re.compile(
    r"[0-9:.,]+[ \t]*-->(?:[ \t]*[0-9:.,]+)?(?:[ \t].*)?"
    r"|-->[ \t]*(?:[0-9]{1,9}:)?[0-9]{2}:[0-9]{2}[.,][0-9]{3}(?:[ \t]+[^\s:]+:[^\s]*)*[ \t]*"
)

# An SRT cue number longer than this is never compared, so int() stays far from Python's
# digit limit for str-to-int conversion.
_MAX_CUE_NUMBER_DIGITS = 9

# A cue's start and end in integer milliseconds (35-D03); None for text without a time.
_CUE_MERGE_GAP_MS = 2000


# The voice tag is <v Name> or <v.class Name>. It has ONE optional class group and exactly ONE
# whitespace character before the name (the name is stripped later), because a repeated class
# group or a run of whitespace before the name backtracks badly on long crafted lines.
VOICE_RE = re.compile(r"<v(?:\.[^\s<>]*)?[ \t]([^<>]*)>")


class _Cue(NamedTuple):
    speaker: str | None
    start_ms: int | None
    end_ms: int | None
    text: str
    # D-14: the line where the cue starts; None for Whisper JSON segments, which have no lines.
    line: int | None = None
    # SRC-011: Whisper starts can be more precise than the millisecond merge clock.
    start_seconds: int | None = None


@dataclass(frozen=True)
class _CaptionDialect:
    timing: re.Pattern[str]
    tags: re.Pattern[str]
    # The one line before the timing line that is format syntax (cue identifier or number).
    identifier: re.Pattern[str]
    # WebVTT only: the WEBVTT file header block, NOTE/STYLE/REGION blocks and <v Name> tags.
    webvtt: bool


_WEBVTT = _CaptionDialect(_VTT_TIMING_RE, _VTT_TAG_RE, re.compile(r".+"), webvtt=True)
# In SRT only a digits-only line before the timing line is syntax (the cue number).
_SRT = _CaptionDialect(_SRT_TIMING_RE, _SRT_TAG_RE, re.compile(r"[0-9]+"), webvtt=False)


def _decode_references(text: str) -> str:
    """35-D18: decode only complete references; anything else stays as typed."""

    def replace(match: re.Match[str]) -> str:
        if match[3] is not None:
            return html.entities.html5.get(match[3] + ";", match[0])
        code = int(match[1]) if match[1] is not None else int(match[2], 16)
        if 0 < code <= 0x10FFFF and not 0xD800 <= code <= 0xDFFF:
            return chr(code)
        return match[0]

    return _REFERENCE_RE.sub(replace, text)


def _caption_text(text: str, dialect: _CaptionDialect) -> str:
    # Tags are removed before references are decoded, so "&lt;ok&gt;" ends as the text "<ok>".
    return " ".join(_decode_references(dialect.tags.sub("", text)).split())


def _timing_ms(match: re.Match[str]) -> tuple[int, int]:
    def milliseconds(hours: str | None, minutes: str, seconds: str, fraction: str) -> int:
        return ((int(hours or 0) * 60 + int(minutes)) * 60 + int(seconds)) * 1000 + int(fraction)

    groups = match.groups()
    return milliseconds(*groups[:4]), milliseconds(*groups[4:8])


def _cue_payload(lines: list[str], dialect: _CaptionDialect) -> tuple[str | None, str]:
    """ING-002, SRC-006: the speaker and the text of one cue payload.

    The speaker is the first voice tag's name, else a valid Name: prefix on the FIRST payload
    line only, else None. A speaker is never guessed from another cue.
    """
    payload = " ".join(lines)
    if dialect.webvtt and (voice := VOICE_RE.search(payload)) is not None:
        name = " ".join(_decode_references(voice[1]).split())
        return name or None, _caption_text(payload, dialect)
    first = lines[0] if lines else ""
    colon = _COLON_SPACE_RE.search(first, 0, _NAME_SEARCH_LIMIT + 1)
    if colon is not None:
        name = _speaker_name(_caption_text(first[: colon.start()], dialect))
        text = _caption_text(" ".join([first[colon.end() :], *lines[1:]]), dialect)
        if name is not None and text:
            return name, text
    return None, _caption_text(payload, dialect)


def _blocks(lines: list[tuple[int, str]]) -> list[list[tuple[int, str]]]:
    """Group numbered non-blank lines into blocks separated by blank lines."""
    blocks: list[list[tuple[int, str]]] = []
    previous = None
    for number, line in lines:
        if previous is None or number != previous + 1:
            blocks.append([])
        blocks[-1].append((number, line))
        previous = number
    return blocks


def _is_webvtt_signature(line: str) -> bool:
    return line == "WEBVTT" or line.startswith(("WEBVTT ", "WEBVTT\t"))


def _read_captions(
    lines: list[tuple[int, str]], dialect: _CaptionDialect
) -> tuple[list[str], list[Utterance], list[int]]:
    """SRC-007, SRC-008, ING-002: walk caption blocks into header, utterances and appended lines.

    In a block with a timing line, the one line before it is the cue identifier (format syntax);
    earlier lines are stray text. A block without a timing line is a # title when it comes
    before any cue or stray text, else stray text. Stray text before the first cue becomes a
    speakerless, untimed utterance; later stray lines are appended to the previous utterance
    and reported.
    """
    header: list[str] = []
    cues: list[_Cue] = []
    # Stray text per cue index, joined once at the end to stay linear.
    strays: dict[int, list[str]] = {}
    appended: list[int] = []
    seen_content = False

    def add_stray(numbered: list[tuple[int, str]]) -> None:
        # 35-D15: a broken timing line is dropped as syntax. Any other line, even one that
        # holds -->, is stray text and is kept (SRC-007).
        parts = [
            (number, text)
            for number, line in numbered
            if not _BROKEN_TIMING_RE.fullmatch(line) and (text := _caption_text(line, dialect))
        ]
        if not parts:
            return
        joined = " ".join(text for _, text in parts)
        if cues:
            strays.setdefault(len(cues) - 1, []).append(joined)
            appended.extend(number for number, _ in parts)
        else:
            # D-14: stray text before the first cue starts at its first kept line.
            cues.append(_Cue(None, None, None, joined, parts[0][0]))

    for index, block in enumerate(_blocks(lines)):
        first = block[0][1]
        if dialect.webvtt and (
            first in ("NOTE", "STYLE", "REGION") or first.startswith(("NOTE ", "NOTE\t"))
        ):
            continue
        file_header = index == 0 and dialect.webvtt and _is_webvtt_signature(first)
        timing_rows = [k for k, (_, line) in enumerate(block) if dialect.timing.fullmatch(line)]
        if not timing_rows:
            if file_header:
                continue
            if not seen_content and not header and first.startswith("#"):
                header.append(first)
                block = block[1:]
            seen_content = seen_content or bool(block)
            add_stray(block)
            continue
        seen_content = True
        at = timing_rows[0]
        cue_number = None
        identifier_line = None
        if file_header:
            before: list[tuple[int, str]] = []
        elif at > 0 and dialect.identifier.fullmatch(block[at - 1][1]):
            before = block[: at - 1]
            identifier_line = block[at - 1][0]
            if not dialect.webvtt and len(block[at - 1][1]) <= _MAX_CUE_NUMBER_DIGITS:
                cue_number = int(block[at - 1][1])
        else:
            before = block[:at]
        add_stray(before)
        # Every valid timing line starts a new cue, even without a blank line before it, as
        # WebVTT cue text ends at a timing line. In SRT, a digits-only line right before a later
        # timing line is that cue's number only when it is the previous cue's number + 1. Any
        # other such line stays text of the previous cue and is reported, as it may be speech.
        for row, at in enumerate(timing_rows):
            # D-14: a cue starts at its identifier line when it has one, else at its timing line.
            line = block[at][0] if identifier_line is None else identifier_line
            identifier_line = None
            end = timing_rows[row + 1] if row + 1 < len(timing_rows) else len(block)
            last_number, last = block[end - 1]
            if (
                row + 1 < len(timing_rows)
                and not dialect.webvtt
                and dialect.identifier.fullmatch(last)
            ):
                if (
                    cue_number is not None
                    and len(last) <= _MAX_CUE_NUMBER_DIGITS
                    and int(last) == cue_number + 1
                ):
                    end -= 1
                    identifier_line = last_number
                else:
                    appended.append(last_number)
            if cue_number is not None:
                # The next cue counts as the next number even when its number line is missing.
                cue_number += 1
            start_ms, end_ms = _timing_ms(dialect.timing.fullmatch(block[at][1]))
            payload = [line for _, line in block[at + 1 : end]]
            speaker, text = _cue_payload(payload, dialect)
            if text:
                start_seconds = None if start_ms is None else start_ms // 1000
                cues.append(_Cue(speaker, start_ms, end_ms, text, line, start_seconds))
    for index, texts in strays.items():
        cues[index] = cues[index]._replace(text=" ".join([cues[index].text, *texts]))
    return header, _merge_cues(cues), appended


def _merge_cues(cues: list[_Cue]) -> list[Utterance]:
    """SRC-007: merge consecutive cues with the same non-null speaker under 2 s apart.

    Both cues must be timed. The merged cue keeps the first start and the last end.
    """
    merged: list[_Cue] = []
    # Joined once at the end: extending the text cue by cue is quadratic.
    parts: list[list[str]] = []
    for cue in cues:
        previous = merged[-1] if merged else None
        if (
            previous is not None
            and cue.speaker is not None
            and cue.speaker == previous.speaker
            and previous.end_ms is not None
            and cue.start_ms is not None
            and cue.start_ms - previous.end_ms < _CUE_MERGE_GAP_MS
        ):
            # The merged cue keeps the first cue's start and line (D-14).
            merged[-1] = previous._replace(end_ms=cue.end_ms)
            parts[-1].append(cue.text)
        else:
            merged.append(cue)
            parts.append([cue.text])
    return [
        Utterance(
            cue.speaker,
            cue.start_seconds,
            " ".join(texts),
            None if cue.end_ms is None else cue.end_ms / 1000,
            source_line=cue.line,
        )
        for cue, texts in zip(merged, parts)
    ]


# ---------------------------------------------------------------------------------------------
# Whisper / WhisperX JSON segments (SRC-005, SRC-007, 35-D06).


def _check_depth(text: str, limits: Limits) -> None:
    depth = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            depth += 1
            if depth > limits.max_json_depth:
                raise ReaderRefusal("max_json_depth")
        elif char in "]}":
            depth -= 1


def _whisper_segments(text: str, limits: Limits) -> list[object] | None:
    """SRC-005: the segments list of a JSON object, or None when the text is not Whisper JSON.

    Malformed JSON falls back to text readers. Check depth even when the decoder
    hits Python's recursion or integer conversion limit.
    """
    if not text.lstrip().startswith("{"):
        return None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    except (ValueError, RecursionError):
        _check_depth(text, limits)
        return None
    _check_depth(text, limits)
    if isinstance(data, dict) and isinstance(data.get("segments"), list):
        for segment in data["segments"]:
            if not isinstance(segment, dict):
                continue
            if isinstance(segment.get("text"), str):
                check_lines(segment["text"], limits)
            for key in ("text", "speaker"):
                # A JSON escape can hold half of a surrogate pair, which cannot be stored as UTF-8.
                if isinstance(segment.get(key), str):
                    segment[key] = markdown.LONE_SURROGATE_RE.sub("\ufffd", segment[key])
        return data["segments"]
    return None


def _decode_transcript(
    raw: bytes, format: str | None, limits: Limits
) -> tuple[str, list[object] | None]:
    text = _decode_bytes(raw)
    segments = _whisper_segments(text, limits) if format in (None, "whisper") else None
    if segments is None:
        check_lines(text, limits)
    return text, segments


# The caption readers allow at most 9 hour digits; a JSON time past that bound is bad too, so
# a huge time never reaches the store or the API.
_MAX_JSON_SECONDS = 999_999_999 * 3600


def _json_ms(value: object) -> int | None:
    """35-D03, 35-D06: seconds as integer milliseconds, or None for a bad time.

    A time must be a number (never a bool), finite, not negative and at most
    999,999,999 hours. A value whose milliseconds overflow a float is bad too.
    """
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    try:
        seconds = float(value)
    except OverflowError:
        return None
    milliseconds = seconds * 1000
    if not math.isfinite(milliseconds) or seconds < 0 or seconds > _MAX_JSON_SECONDS:
        return None
    return round(milliseconds)


def _segment_problem(segment: object) -> Diagnostic | None:
    """35-D06: why a segment makes the file unreadable, or None when its shape is fine."""
    if not isinstance(segment, dict):
        return Diagnostic("is not an object")
    if not isinstance(segment.get("text"), str):
        return Diagnostic("has no text string")
    if not isinstance(segment.get("speaker"), str | None):
        return Diagnostic("has a speaker that is not a string")
    return None


def _read_segments(segments: list[object]) -> list[Utterance]:
    """35-D06: segments become cues, merged under SRC-007.

    A segment that is not an object, a text that is not a string, or a speaker that is not a
    string or null makes the file unreadable (ValueError naming the segment index). A bad start
    or end keeps the text with no time. Text that is empty after stripping is skipped.
    """
    cues: list[_Cue] = []
    for index, segment in enumerate(segments):
        problem = _segment_problem(segment)
        if problem is not None:
            raise ValueError(Diagnostic("cannot read Whisper JSON: segment {} {}", index, problem))
        text, speaker = segment["text"], segment.get("speaker")
        start = segment.get("start")
        start_ms = _json_ms(start)
        end_ms = _json_ms(segment.get("end"))
        if start_ms is None or end_ms is None:
            start_ms = end_ms = None
        text = text.strip()
        if text:
            name = " ".join(speaker.split()) if speaker is not None else ""
            start_seconds = None
            if start_ms is not None and isinstance(start, (int, float)):
                start_seconds = math.floor(float(start))
            cues.append(_Cue(name or None, start_ms, end_ms, text, start_seconds=start_seconds))
    return _merge_cues(cues)


def _choose_reader(lines: list[tuple[int, str]]) -> str:
    """SRC-005: WebVTT and SRT by their signatures; then speaker lines when at least half are."""
    if lines and _is_webvtt_signature(lines[0][1]):
        return "webvtt"
    if (
        len(lines) > 1
        and _SRT.identifier.fullmatch(lines[0][1])
        and lines[1][0] == lines[0][0] + 1
        and _SRT_TIMING_RE.fullmatch(lines[1][1])
    ):
        return "srt"
    speaker_lines = sum(1 for _, line in lines if _speaker_line(line) is not None)
    return "speaker-lines" if lines and 2 * speaker_lines >= len(lines) else "paragraphs"


# Comment 78: a header line is a date or duration when every letter run left after removing
# digits, separators and punctuation is one of these English words.
_DATE_OR_DURATION_WORDS = frozenset(
    {
        "date",
        "time",
        "duration",
        "h",
        "hr",
        "hrs",
        "hour",
        "hours",
        "min",
        "mins",
        "minute",
        "minutes",
        "sec",
        "s",
        "january",
        "february",
        "march",
        "april",
        "may",
        "june",
        "july",
        "august",
        "september",
        "october",
        "november",
        "december",
        "jan",
        "feb",
        "mar",
        "apr",
        "jun",
        "jul",
        "aug",
        "sep",
        "oct",
        "nov",
        "dec",
        "about",
        "approx",
        "approximately",
        "an",
        "a",
    }
)
# Unicode letter runs: digits, "_", punctuation and spaces fall between runs.
_LETTER_RUN_RE = re.compile(r"[^\W\d_]+")


# One ISO 8601 date-time token: YYYY-MM-DD, T, hh:mm, optional :ss and fraction, optional Z or
# offset, not followed by a letter or digit. Its T and Z are separators (35-D11, locked A1).
# Fixed digit counts and no nested quantifiers keep each attempt short.
_ISO_DATE_TIME_RE = re.compile(
    r"(?<![0-9])[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
    r"(?::[0-9]{2}(?:[.,][0-9]{1,9})?)?(?:Z|[+-][0-9]{2}:?[0-9]{2})?(?![0-9A-Za-z])"
)


def _is_date_or_duration(line: str) -> bool:
    """SRC-008 with ticket comment 78: True when the line may never be the title (35-D11).

    ISO date-time tokens are removed first. The line is then a date or duration when every
    remaining letter run is in the closed English word set. "and" is not in it (locked A2).
    """
    line = _ISO_DATE_TIME_RE.sub(" ", line)
    return all(word.casefold() in _DATE_OR_DURATION_WORDS for word in _LETTER_RUN_RE.findall(line))


_ISO_DATE_RE = re.compile(r"(?<![0-9])[0-9]{4}-[0-9]{2}-[0-9]{2}(?![0-9])")


def _iso_date(match: re.Match[str] | None) -> datetime.date | None:
    if match is None:
        return None
    try:
        return datetime.date.fromisoformat(match[0])
    except ValueError:
        return None


def _title_and_date(
    header: list[str],
    meeting_id: str | None,
    filename: str | None,
    drive_created_time: datetime.datetime | None,
) -> tuple[str | None, datetime.date | None]:
    """SRC-008: the title and date from the header, the file name and the Drive time."""
    title = None
    for line in header:
        if line.startswith("#") and (text := line.lstrip("#").strip()):
            title = text
            break
    if title is None:
        title = next((line for line in header if not _is_date_or_duration(line)), meeting_id)
    return title, reader_date(header, filename, drive_created_time)


def reader_date(
    header: Sequence[str],
    filename: str | None,
    drive_created_time: datetime.datetime | None,
) -> datetime.date | None:
    """SRC-008: the first ISO date in the header, else at the start of the file name, else
    the Drive created time (UTC), else None."""
    day = next(
        (
            day
            for line in header
            for match in _ISO_DATE_RE.finditer(line)
            if (day := _iso_date(match)) is not None
        ),
        None,
    )
    if day is None and filename is not None:
        day = _iso_date(_ISO_DATE_RE.match(Path(filename).name))
    if day is None and drive_created_time is not None:
        # An aware time is converted to UTC; a naive time is taken as UTC already (35-D10).
        if drive_created_time.tzinfo is not None:
            drive_created_time = drive_created_time.astimezone(datetime.UTC)
        day = drive_created_time.date()
    return day


_NON_ID_RUN_RE = re.compile(r"(?:[^\w-]|_)+")


def meeting_id_from_name(name: str) -> str:
    """SRC-004 id rule: the file name without suffix, lower-cased, other runs become "-"."""
    meeting_id = _NON_ID_RUN_RE.sub("-", Path(name).stem.lower()).strip("-")
    return meeting_id or "meeting"


def _report(reader: str, utterances: list[Utterance], appended: list[int]) -> ParseReport:
    count = len(utterances)
    missing_time = sum(1 for u in utterances if u.start_seconds is None)
    return ParseReport(
        reader=reader,
        utterance_count=count,
        appended_lines=tuple(appended),
        missing_speaker=sum(1 for u in utterances if u.speaker is None),
        missing_time=missing_time,
        timed_share=(count - missing_time) / count,
    )


def _read_lines(
    reader: str, lines: list[tuple[int, str]]
) -> tuple[list[str], list[Utterance], list[int]]:
    if reader == "webvtt":
        return _read_captions(lines, _WEBVTT)
    if reader == "srt":
        return _read_captions(lines, _SRT)
    if reader == "speaker-lines":
        return _read_speaker_lines(lines)
    return _read_paragraphs(lines)


def _is_docx_name(filename: str | None) -> bool:
    """SRC-005, 35-D13: a .docx suffix, compared without case."""
    return filename is not None and Path(filename).name.lower().endswith(".docx")


def _read_docx(raw: bytes, limits: Limits) -> tuple[list[str], list[Utterance], list[int]]:
    """SRC-005, SRC-008, 35-D13: DOCX paragraphs read as numbered text lines.

    The speaker-lines rule reads them, so the lines before the first speaker line are the
    header (SRC-008); a DOCX without any speaker line falls back to the paragraphs rule.
    Bytes that are not a DOCX package raise ValueError("cannot read the file as DOCX").
    """
    # Imported here so that importing mnv.ingest does not load python-docx and lxml.
    from mnv.docx_text import docx_lines

    lines = [
        (number, line.strip(" \t"))
        for number, line in enumerate(docx_lines(raw, limits), start=1)
        if not _blank(line)
    ]
    return _read_speaker_lines(lines)


def parse_transcript_bytes(
    raw: bytes,
    *,
    filename: str | None = None,
    format: str | None = None,
    meeting_id: str | None = None,
    drive_created_time: datetime.datetime | None = None,
    limits: Limits = DEFAULT_LIMITS,
) -> Transcript:
    """Read one transcript file's bytes with the chosen or the named reader (SRC-005).

    Raises ValueError for an unknown reader name or bytes that cannot be decoded, and
    EmptyTranscriptError (a ValueError) when the file has no utterances (SRC-009).
    """
    check_size(raw, limits)
    if format is not None and format not in READERS:
        readers = Diagnostic(", ".join(READERS))
        raise ValueError(Diagnostic("unknown reader {}: expected one of {}", repr(format), readers))
    markdown_title = markdown_day = None
    if format is None and filename is not None and filename.lower().endswith(".md"):
        text = _decode(raw, limits)

        def is_speaker(line: str) -> bool:
            return _speaker_line(line) is not None

        markdown_title, markdown_day, offset, speaker_rule = markdown.front_matter(text, is_speaker)
        headings, body, literal_lines = markdown.separate_headings(text, offset, speaker_rule)
        first = next((n for n, line in body if n not in literal_lines and is_speaker(line)), None)
        if first is not None:
            reader = "speaker-lines"
            # Keep preamble headings as metadata and omit later section headings.
            body.extend((n, line) for n, line in headings if n < first)
            # Keep literal preamble text as paragraphs outside the metadata header.
            preamble = [(n, line) for n, line in body if n < first and n in literal_lines]
            speech = [(n, line) for n, line in body if n >= first or n not in literal_lines]
            header, utterances, appended = _read_speaker_lines(
                sorted(speech), literal_lines=literal_lines
            )
            if preamble:
                _, paragraphs, _ = _read_paragraphs(preamble, extract_title=False)
                utterances[:0] = paragraphs
        else:
            reader = "paragraphs"
            header, utterances, appended = _read_paragraphs(body, extract_title=False)
            if headings and (not body or headings[0][0] < body[0][0]):
                header.insert(0, headings[0][1])
    elif format == "docx" or (format is None and _is_docx_name(filename)):
        # 35-D13: chosen by the name before any decoding; DOCX bytes are never read as text.
        reader = "docx"
        header, utterances, appended = _read_docx(raw, limits)
    else:
        text, segments = _decode_transcript(raw, format, limits)
        if format == "whisper" and segments is None:
            raise ValueError(Diagnostic("cannot read the file as Whisper JSON"))
        if segments is not None:
            # JSON has no header and no stray lines (SRC-008, SRC-009).
            reader = "whisper"
            header, utterances, appended = [], _read_segments(segments), []
        else:
            lines = _numbered_lines(text)
            reader = format if format is not None else _choose_reader(lines)
            header, utterances, appended = _read_lines(reader, lines)
    # SRC-009: an utterance whose text is only whitespace holds no words, so it does not count.
    utterances = [utterance for utterance in utterances if utterance.text.strip()]
    if not utterances:
        raise EmptyTranscriptError()
    if meeting_id is None and filename is not None:
        meeting_id = meeting_id_from_name(filename)
    title, day = _title_and_date(header, meeting_id, filename, drive_created_time)
    return Transcript(
        markdown_title or title,
        utterances,
        tuple(header),
        markdown_day or day,
        _report(reader, utterances, appended),
    )


def transcript_text(
    raw: bytes, *, filename: str | None = None, format: str | None = None, limits: Limits = DEFAULT_LIMITS
) -> str:
    """The text routing reads for `keywords` and the classify pre-score (D-08, COL-001, COL-002).

    The reader is chosen as `parse_transcript_bytes` chooses it. Line-based formats (txt, vtt,
    srt) give the decoded file text. DOCX gives its paragraph lines joined by "\\n". Whisper
    JSON gives its segment texts, stripped and joined by "\\n", so JSON syntax never reaches a
    keyword rule (phase 39 resolution 2, a refinement of D-08). Bytes that cannot be decoded
    raise the same ValueError family as the readers.
    """
    check_size(raw, limits)
    if format == "docx" or (format is None and _is_docx_name(filename)):
        # Imported here so that importing mnv.ingest does not load python-docx and lxml.
        from mnv.docx_text import docx_lines

        return "\n".join(docx_lines(raw, limits))
    text, segments = _decode_transcript(raw, format, limits)
    if segments is not None:
        return "\n".join(
            segment["text"].strip()
            for segment in segments
            if isinstance(segment, dict) and isinstance(segment.get("text"), str)
        )
    return text


def format_parse_report(report: ParseReport) -> str:
    """SRC-009: the one-line summary; timed=<k>/<n> is exact, nothing is rounded (35-D08)."""
    appended = ",".join(str(number) for number in report.appended_lines) or "none"
    timed = report.utterance_count - report.missing_time
    return (
        f"reader={report.reader} utterances={report.utterance_count} appended={appended}"
        f" no_speaker={report.missing_speaker} no_time={report.missing_time}"
        f" timed={timed}/{report.utterance_count}"
    )
