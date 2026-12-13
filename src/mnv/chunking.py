"""Group the utterances of one meeting into chunks (ING-003).

Requirement source: openspec/specs/ingest/spec.md
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

MAX_WORDS = 120


class UtteranceLike(Protocol):
    """The utterance shape the chunker reads; the transcript readers produce it."""

    @property
    def speaker(self) -> str | None: ...

    @property
    def start_seconds(self) -> int | float | None: ...

    @property
    def text(self) -> str: ...


@dataclass(frozen=True)
class Chunk:
    meeting_id: str
    # A speaker or the start may be None (ING-002); the start is the first utterance's start.
    speakers: list[str | None]
    start_seconds: int | float | None
    text: str


def chunk_utterances(utterances: Iterable[UtteranceLike], meeting_id: str) -> list[Chunk]:
    """Group consecutive utterances into chunks of at most MAX_WORDS words.

    An utterance is never split. An utterance with more than MAX_WORDS words ends up
    in a chunk of its own. ``meeting_id`` is the transcript file name without extension,
    for example ``2026-11-03-weekly-sync``; the caller derives it, for example with
    ``pathlib.Path(file).stem``.

    Utterances whose text is empty or only whitespace are skipped: they add no chunk,
    speaker, start time or text.
    """
    chunks: list[Chunk] = []
    group: list[UtteranceLike] = []
    words = 0
    for utterance in utterances:
        if not utterance.text.strip():
            continue  # Empty or whitespace-only text adds no chunk, speaker or start time.
        count = len(utterance.text.split())
        if group and words + count > MAX_WORDS:
            chunks.append(_make_chunk(meeting_id, group))
            group, words = [], 0
        group.append(utterance)
        words += count
    if group:
        chunks.append(_make_chunk(meeting_id, group))
    return chunks


def _make_chunk(meeting_id: str, group: list[UtteranceLike]) -> Chunk:
    return Chunk(
        meeting_id=meeting_id,
        # Unique speaker names in order of first appearance, a fresh list per chunk.
        speakers=list(dict.fromkeys(u.speaker for u in group)),
        start_seconds=group[0].start_seconds,
        text=" ".join(u.text for u in group),
    )
