"""Build linked utterance and topic segment layers for one transcript."""

from dataclasses import dataclass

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


def build_layers(
    meeting_id: str, transcript: Transcript, embedder: HashEmbedder | Model2VecEmbedder
) -> tuple[list[UtteranceItem], list[SegmentItem]]:
    """Return chronological records, keeping utterance positions in source order."""
    kept = (u for u in transcript.utterances if u.text.strip())
    rows = sorted(enumerate(kept, 1), key=lambda row: row[1].start_seconds)
    if not rows:
        return [], []

    vectors = embedder.embed([u.text for _, u in rows])
    cuts = [0, len(rows)]
    spans = list(zip(cuts, cuts[1:]))
    texts = [" ".join(u.text for _, u in rows[start:end]) for start, end in spans]
    segment_vectors = embedder.embed(texts)
    items = []
    segments = []
    for number, (start, end) in enumerate(spans, 1):
        segment_id = f"{meeting_id}#s{number:02}"
        members = [
            UtteranceItem(
                f"{meeting_id}#u{pos:04}", meeting_id, segment_id, pos,
                u.speaker, u.start_seconds, u.text, vector,
            )
            for (pos, u), vector in zip(rows[start:end], vectors[start:end], strict=True)
        ]
        items.extend(members)
        segments.append(SegmentItem(
            segment_id, meeting_id, number, members[0].start_seconds,
            members[-1].start_seconds, list(dict.fromkeys(u.speaker for u in members)),
            [u.utterance_id for u in members], texts[number - 1], segment_vectors[number - 1],
        ))
    return items, segments
