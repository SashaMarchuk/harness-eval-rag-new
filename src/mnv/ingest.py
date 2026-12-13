"""Read meeting transcripts (ING-001, ING-002, SRC-005 to SRC-009).

The requirement text lives in openspec/specs/ingest/spec.md and, for the readers chosen by
parse_transcript_bytes, in openspec/changes/add-providers-and-readers/specs/sources/spec.md and
openspec/changes/add-providers-and-readers/specs/ingest/spec.md.
"""

import codecs
import datetime
import html
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Utterance:
    # None means no speaker or no time (ING-002); display code maps it, the data keeps None.
    speaker: str | None
    start_seconds: int | None
    text: str
    end_seconds: float | None = None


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


# Applied with fullmatch to a stripped line. One negated class before a literal colon keeps
# matching linear on long lines. [0-9] is used because \d also matches non-ASCII digits.
UTTERANCE_RE = re.compile(r"\[([0-9]{2}):([0-9]{2}):([0-9]{2})\]([^:]*):(.*)")


def parse_txt(text: str) -> Transcript:
    lines = text.splitlines()
    title = None
    if lines and lines[0].startswith("#"):
        title = lines[0][1:].strip()
        lines = lines[1:]
    utterances = []
    for line in lines:
        match = UTTERANCE_RE.fullmatch(line.strip())
        if match is None:
            continue
        hours, minutes, seconds, speaker, body = match.groups()
        speaker, body = speaker.strip(), body.strip()
        if not speaker or not body:
            continue
        start_seconds = int(hours) * 3600 + int(minutes) * 60 + int(seconds)
        utterances.append(Utterance(speaker, start_seconds, body))
    return Transcript(title, utterances)


def read_txt(path: str | os.PathLike[str]) -> Transcript:
    return parse_txt(Path(path).read_text(encoding="utf-8-sig"))


def read_txt_dir(directory: str | os.PathLike[str]) -> list[tuple[Path, Transcript]]:
    paths = sorted(p for p in Path(directory).iterdir() if p.suffix == ".txt" and p.is_file())
    return [(path, read_txt(path)) for path in paths]


UNKNOWN_SPEAKER = "Unknown"

# Applied with fullmatch to a stripped line. Hours are optional and have two or more digits;
# minutes and seconds have exactly two digits; the fraction has exactly three digits and is
# ignored. [0-9] is used because \d also matches non-ASCII digits. Settings after the end time
# are accepted and ignored.
_END_TIMESTAMP = r"(?:[0-9]{2,}:)?[0-9]{2}:[0-9]{2}\.[0-9]{3}"
CUE_TIMING_RE = re.compile(
    r"(?:([0-9]{2,}):)?([0-9]{2}):([0-9]{2})\.[0-9]{3}[ \t]+-->[ \t]+"
    + _END_TIMESTAMP
    + r"(?:[ \t].*)?"
)

# The voice tag is <v Name> or <v.class Name>. It has ONE optional class group and exactly ONE
# whitespace character before the name (the name is stripped later), because a repeated class
# group or a run of whitespace before the name backtracks badly on long crafted lines.
VOICE_RE = re.compile(r"<v(?:\.[^\s<>]*)?[ \t]([^<>]*)>")

# Any tag needs a letter or digit after < or </, so a stray "a < b" stays text. The negated
# class keeps each attempt short.
TAG_RE = re.compile(r"</?[A-Za-z0-9][^<>]*>")


def parse_vtt(text: str) -> Transcript:
    utterances = []
    block: list[str] = []
    # WebVTT recognizes CRLF, CR and LF as line terminators.
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for line in lines + [""]:
        if line.strip(" \t"):
            block.append(line)
            continue
        if block:
            utterance = _cue_to_utterance(block)
            if utterance is not None:
                utterances.append(utterance)
            block = []
    return Transcript(None, utterances)


def _cue_to_utterance(lines: list[str]) -> Utterance | None:
    first = lines[0].strip(" \t")
    if first in ("NOTE", "STYLE", "REGION") or first.startswith(("NOTE ", "NOTE\t")):
        return None
    for index, line in enumerate(lines):
        match = CUE_TIMING_RE.fullmatch(line.strip())
        if match is not None:
            break
    else:
        return None
    hours, minutes, seconds = match.groups()
    start_seconds = int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds)
    payload = " ".join(line.strip() for line in lines[index + 1 :])
    voice = VOICE_RE.search(payload)
    speaker = " ".join(html.unescape(voice.group(1)).split()) if voice else ""
    # Tags are removed before entities are decoded, so "&lt;ok&gt;" stays text.
    body = " ".join(html.unescape(TAG_RE.sub("", payload)).split())
    if not body:
        return None
    return Utterance(speaker or UNKNOWN_SPEAKER, start_seconds, body)


def read_vtt(path: str | os.PathLike[str]) -> Transcript:
    return parse_vtt(Path(path).read_text(encoding="utf-8-sig"))


def read_transcript(path: str | os.PathLike[str]) -> Transcript:
    """Read a .txt or .vtt transcript, chosen by the file suffix (case-sensitive)."""
    suffix = Path(path).suffix
    if suffix == ".txt":
        return read_txt(path)
    if suffix == ".vtt":
        return read_vtt(path)
    raise ValueError(f"unsupported transcript suffix {suffix!r}: expected .txt or .vtt")


# ---------------------------------------------------------------------------------------------
# Byte-level reader entry point (SRC-005 to SRC-009, ING-001).

# SRC-005 reader ids, in the SRC-005 choice order, limited to the readers implemented so far.
READERS = ("speaker-lines", "paragraphs")


class EmptyTranscriptError(ValueError):
    """SRC-009: a file with zero utterances is an error, not an empty meeting."""

    def __init__(self) -> None:
        super().__init__("transcript contains no utterances")


# Physical line ends: CRLF, CR or LF only. str.splitlines() would also split on U+2028, U+0085,
# form feed and others, which shifts line numbers and can cut one speaker line in two.
_LINE_BREAK_RE = re.compile(r"\r\n|\r|\n")


def _decode(raw: bytes) -> str:
    """SRC-007: UTF-8 with or without BOM, or UTF-16 with BOM; anything else is strict UTF-8.

    UnicodeDecodeError (a ValueError) propagates for bytes that are not valid UTF-8.
    """
    if raw.startswith(codecs.BOM_UTF8):
        return raw.decode("utf-8-sig")
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return raw.decode("utf-16")
    return raw.decode("utf-8")


def _blank(line: str) -> bool:
    return not line.strip(" \t")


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
    name = label.strip(" \t")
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
) -> tuple[list[str], list[Utterance], list[int]]:
    """SRC-006, SRC-007, SRC-008, ING-001: header lines, utterances, appended line numbers."""
    header: list[str] = []
    utterances: list[Utterance] = []
    appended: list[int] = []
    for number, line in lines:
        parsed = _speaker_line(line)
        if parsed is not None:
            # Consecutive lines by one speaker stay separate utterances (ING-001).
            utterances.append(Utterance(*parsed))
        elif not utterances:
            header.append(line)
        else:
            previous = utterances[-1]
            utterances[-1] = Utterance(
                previous.speaker, previous.start_seconds, f"{previous.text} {line}"
            )
            appended.append(number)
    return header, utterances, appended


def _read_paragraphs(
    numbered: list[tuple[int, str]],
) -> tuple[list[str], list[Utterance], list[int]]:
    """35-D19: a first # line is the header; each blank-line-separated block is one utterance.

    The blocks have no speaker and no time, and nothing is reported as appended.
    """
    header: list[str] = []
    if numbered and numbered[0][1].startswith("#"):
        header.append(numbered[0][1])
        numbered = numbered[1:]
    utterances: list[Utterance] = []
    block: list[str] = []
    previous_number = None
    for number, line in numbered:
        if block and number != previous_number + 1:
            utterances.append(Utterance(None, None, " ".join(block)))
            block = []
        block.append(line)
        previous_number = number
    if block:
        utterances.append(Utterance(None, None, " ".join(block)))
    return header, utterances, []


def _choose_reader(lines: list[tuple[int, str]]) -> str:
    """SRC-005 for text: speaker lines when at least half of all non-blank lines are."""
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
    return title, day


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


def parse_transcript_bytes(
    raw: bytes,
    *,
    filename: str | None = None,
    format: str | None = None,
    meeting_id: str | None = None,
    drive_created_time: datetime.datetime | None = None,
) -> Transcript:
    """Read one transcript file's bytes with the chosen or the named reader (SRC-005).

    Raises ValueError for an unknown reader name or bytes that cannot be decoded, and
    EmptyTranscriptError (a ValueError) when the file has no utterances (SRC-009).
    """
    if format is not None and format not in READERS:
        raise ValueError(f"unknown reader {format!r}: expected one of {', '.join(READERS)}")
    lines = _numbered_lines(_decode(raw))
    reader = format if format is not None else _choose_reader(lines)
    if reader == "speaker-lines":
        header, utterances, appended = _read_speaker_lines(lines)
    else:
        header, utterances, appended = _read_paragraphs(lines)
    if not utterances:
        raise EmptyTranscriptError()
    if meeting_id is None and filename is not None:
        meeting_id = meeting_id_from_name(filename)
    title, day = _title_and_date(header, meeting_id, filename, drive_created_time)
    return Transcript(title, utterances, tuple(header), day, _report(reader, utterances, appended))


def format_parse_report(report: ParseReport) -> str:
    """SRC-009: the one-line summary; timed=<k>/<n> is exact, nothing is rounded (35-D08)."""
    appended = ",".join(str(number) for number in report.appended_lines) or "none"
    timed = report.utterance_count - report.missing_time
    return (
        f"reader={report.reader} utterances={report.utterance_count} appended={appended}"
        f" no_speaker={report.missing_speaker} no_time={report.missing_time}"
        f" timed={timed}/{report.utterance_count}"
    )
