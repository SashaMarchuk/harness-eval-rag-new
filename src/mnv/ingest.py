"""Read plain-text and WebVTT meeting transcripts (ING-001, ING-002).

The requirement text lives in openspec/changes/add-search-core/specs/ingest/spec.md.
"""

import html
import os
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Utterance:
    speaker: str
    start_seconds: int
    text: str


@dataclass(frozen=True)
class Transcript:
    title: str | None
    utterances: list[Utterance]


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
