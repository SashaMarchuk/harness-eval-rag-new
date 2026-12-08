"""Build linked utterance and topic segment layers for one transcript."""

from bisect import bisect_left
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.ingest import Transcript


@dataclass(frozen=True)
class UtteranceItem:
    utterance_id: str
    meeting_id: str
    segment_id: str
    position: int
    speaker: str
    start_seconds: int
    text: str
    embedding: np.ndarray


@dataclass(frozen=True)
class SegmentItem:
    segment_id: str
    meeting_id: str
    position: int
    start_seconds: int
    last_start_seconds: int
    speakers: list[str]
    utterance_ids: list[str]
    text: str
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
    meeting_id: str, transcript: Transcript, embedder: HashEmbedder | Model2VecEmbedder
) -> tuple[list[UtteranceItem], list[SegmentItem]]:
    """Return chronological records, keeping utterance positions in source order."""
    kept = (u for u in transcript.utterances if u.text.strip())
    rows = sorted(enumerate(kept, 1), key=lambda row: row[1].start_seconds)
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
