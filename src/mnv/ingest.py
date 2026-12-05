"""Read plain-text meeting transcripts (ING-001).

The requirement text lives in openspec/changes/add-search-core/specs/ingest/spec.md.
"""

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
