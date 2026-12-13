"""Build linked utterance, topic segment and meeting layers for one transcript."""

import re
from bisect import bisect_left
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from math import ldexp

import numpy as np

from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.ingest import Transcript
from mnv.openai_embeddings import OpenAIEmbedder


@dataclass(frozen=True)
class UtteranceItem:
    utterance_id: str
    meeting_id: str
    segment_id: str
    position: int
    speaker: str | None
    start_seconds: int | None
    text: str
    embedding: np.ndarray


@dataclass(frozen=True)
class SegmentItem:
    segment_id: str
    meeting_id: str
    position: int
    start_seconds: int | None
    last_start_seconds: int | None
    speakers: list[str | None]
    utterance_ids: list[str]
    text: str
    embedding: np.ndarray


@dataclass(frozen=True)
class MeetingItem:
    meeting_id: str
    title: str
    date: str | None
    participants: list[str | None]
    duration_seconds: int | None
    summary: str
    segment_ids: list[str]
    embedding: np.ndarray


def _gap_scores(vectors: np.ndarray) -> np.ndarray:
    """Score each gap using the two neighboring windows on either side."""
    vectors = np.asarray(vectors, dtype=np.float64)
    means = (vectors[:-1] + vectors[1:]) / 2
    windows = np.vstack((vectors[0], means, vectors[-1]))
    norms = np.linalg.norm(windows, axis=1, keepdims=True)
    np.divide(windows, norms, out=windows, where=norms != 0)
    return np.einsum("ij,ij->i", windows[:-2], windows[2:])


def _boundaries(scores: np.ndarray) -> list[int]:
    n = len(scores) + 1
    cuts = [0, n]
    # Center first so identical, non-binary scores have an exact zero deviation.
    centered = scores - scores.min()
    threshold = centered.mean() - 0.5 * centered.std()
    candidates = np.flatnonzero(centered < threshold)
    for index in candidates[np.argsort(scores[candidates], kind="stable")]:
        gap = int(index) + 1
        at = bisect_left(cuts, gap)
        if gap - cuts[at - 1] >= 3 and cuts[at] - gap >= 3:
            cuts.insert(at, gap)
    at = 0
    while at < len(cuts) - 1:
        start, end = cuts[at], cuts[at + 1]
        if end - start > 12:
            first = start + 3
            legal_scores = scores[first - 1 : end - 3]
            cuts.insert(at + 1, first + int(np.argmin(legal_scores)))
        else:
            at += 1
    return cuts


def build_layers(
    meeting_id: str, transcript: Transcript,
    embedder: HashEmbedder | Model2VecEmbedder | OpenAIEmbedder,
) -> tuple[list[UtteranceItem], list[SegmentItem]]:
    """Return chronological records, keeping utterance positions in source order.

    Records are sorted by start only when every kept utterance has a time. With any untimed
    utterance the source order is kept, because no time can place it (ING-002).
    """
    kept = [u for u in transcript.utterances if u.text.strip()]
    rows = list(enumerate(kept, 1))
    if all(u.start_seconds is not None for u in kept):
        rows.sort(key=lambda row: row[1].start_seconds)
    if not rows:
        raise ValueError(f"Transcript {meeting_id!r} has no nonblank utterances")

    vectors = embedder.embed([u.text for _, u in rows])
    cuts = _boundaries(_gap_scores(vectors)) if len(rows) >= 6 else [0, len(rows)]
    spans = list(pairwise(cuts))
    texts = [" ".join(u.text for _, u in rows[start:end]) for start, end in spans]
    segment_vectors = embedder.embed(texts)
    items = []
    segments = []
    for number, (start, end) in enumerate(spans, 1):
        segment_id = f"{meeting_id}#s{number:02}"
        members = [
            UtteranceItem(
                f"{meeting_id}#u{pos:04}",
                meeting_id,
                segment_id,
                pos,
                u.speaker,
                u.start_seconds,
                u.text,
                vector,
            )
            for (pos, u), vector in zip(rows[start:end], vectors[start:end], strict=True)
        ]
        items.extend(members)
        segments.append(
            SegmentItem(
                segment_id,
                meeting_id,
                number,
                members[0].start_seconds,
                members[-1].start_seconds,
                list(dict.fromkeys(u.speaker for u in members)),
                [u.utterance_id for u in members],
                texts[number - 1],
                segment_vectors[number - 1],
            )
        )
    return items, segments


def _meeting_date(meeting_id: str) -> str | None:
    prefix = meeting_id[:10]
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", prefix):
        try:
            return date.fromisoformat(prefix).isoformat()
        except ValueError:
            return None
    return None


def _extractive_summary(items: list[UtteranceItem]) -> str:
    # Every finite float32 is an integer multiple of 2**-149. In these units
    # Python integer sums and dot products are exact, even for subnormals.
    vectors = [[int(ldexp(x, 149)) for x in item.embedding] for item in items]
    total = list(map(sum, zip(*vectors, strict=True)))
    # Normalizing a nonzero total scales all scores equally. A zero total ties all turns.
    scores = [sum(x * y for x, y in zip(vector, total, strict=True)) for vector in vectors]
    selected = sorted(range(len(items)), key=scores.__getitem__, reverse=True)[:3]
    return " ".join(items[i].text for i in sorted(selected))


def build_meeting_layers(
    meeting_id: str, transcript: Transcript,
    embedder: HashEmbedder | Model2VecEmbedder | OpenAIEmbedder,
) -> tuple[list[UtteranceItem], list[SegmentItem], MeetingItem]:
    """Build all three linked layers for a single transcript."""
    items, segments = build_layers(meeting_id, transcript, embedder)
    title = transcript.title or meeting_id
    summary = _extractive_summary(items)
    meeting = MeetingItem(
        meeting_id=meeting_id,
        title=title,
        # SRC-008: the reader's date (header, then file name, then Drive time) wins. A
        # transcript built by hand has no date, so the meeting id prefix is the fallback.
        date=(
            transcript.date.isoformat()
            if transcript.date is not None
            else _meeting_date(meeting_id)
        ),
        participants=list(dict.fromkeys(item.speaker for item in items)),
        duration_seconds=max(
            (item.start_seconds for item in items if item.start_seconds is not None), default=None
        ),
        summary=summary,
        segment_ids=[segment.segment_id for segment in segments],
        embedding=embedder.embed([f"{title}. {summary}"])[0],
    )
    return items, segments, meeting
