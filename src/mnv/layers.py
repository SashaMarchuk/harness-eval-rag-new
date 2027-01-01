"""Build linked utterance, window, segment and meeting layers for one transcript.

LAY-001 and LAY-003 to LAY-006 (store format 2); the requirement text is in
openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md.
"""

import re
from bisect import bisect_left
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from math import ldexp
from typing import NamedTuple

import numpy as np

from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.ingest import Transcript
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.terms import term_rows
from mnv.windows import LayerSettings, Record, build_windows, window_header


@dataclass(frozen=True)
class UtteranceItem:
    utterance_id: str
    meeting_id: str
    segment_id: str
    window_ids: list[str]
    position: int
    speaker: str | None
    start_seconds: int | None
    end_seconds: float | None
    source_line: int | None
    text: str
    text_original: str | None
    language: str | None
    embedding: np.ndarray


@dataclass(frozen=True)
class WindowItem:
    window_id: str
    meeting_id: str
    segment_id: str
    position: int
    first_utterance: str
    last_utterance: str
    start_seconds: int | None
    speakers: list[str | None]
    header: str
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
    window_ids: list[str]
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
    metadata: list[str]
    segment_ids: list[str]
    embedding: np.ndarray


class MeetingLayers(NamedTuple):
    """All layers of one meeting plus its keyword rows (SEM-002)."""

    utterances: list[UtteranceItem]
    windows: list[WindowItem]
    segments: list[SegmentItem]
    meeting: MeetingItem
    # Rows (item_type, item_id, term, tf) and (item_type, item_id, length).
    terms: list[tuple[str, str, str, int]]
    term_docs: list[tuple[str, str, int]]


class SegmentCountError(ValueError):
    """The windows of a meeting are too few for its stored segments."""


@dataclass(frozen=True)
class StoredLayers:
    """What `mnv rebuild` keeps of a meeting's layers (STO-005)."""

    summary: str | None = None
    # Each segment that notes refer to: the place of its first window and its generated title.
    # A place is an utterance position and a number among the windows that start with it.
    segments: Sequence[tuple[tuple[int, int], str | None]] = ()


NO_STORED_LAYERS = StoredLayers()


def window_places(first_utterances: Sequence[int]) -> list[tuple[int, int]]:
    """Number the windows that start with the same utterance, as the pieces of a long turn do."""
    seen = Counter()
    places = []
    for first in first_utterances:
        places.append((first, seen[first]))
        seen[first] += 1
    return places


def _stored_cuts(starts: list[tuple[int, int]], places: list[tuple[int, int]]) -> list[int]:
    """Move stored segment starts to new windows. Every segment keeps at least one window."""
    if len(places) < len(starts):
        raise SegmentCountError(
            f"{len(starts)} segments with notes do not fit {len(places)} windows. "
            "Lower layers.window_max_tokens"
        )
    cuts = [0]
    for number, start in enumerate(starts[1:], 1):
        last = len(places) - len(starts) + number
        cuts.append(min(max(bisect_left(places, start), cuts[-1] + 1), last))
    return [*cuts, len(places)]


def _gap_scores(vectors: np.ndarray) -> np.ndarray:
    """Score each gap using the two neighboring windows on either side."""
    vectors = np.asarray(vectors, dtype=np.float64)
    means = (vectors[:-1] + vectors[1:]) / 2
    windows = np.vstack((vectors[0], means, vectors[-1]))
    norms = np.linalg.norm(windows, axis=1, keepdims=True)
    np.divide(windows, norms, out=windows, where=norms != 0)
    return np.einsum("ij,ij->i", windows[:-2], windows[2:])


def _boundaries(scores: np.ndarray, max_windows: int) -> list[int]:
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
        if end - start > max_windows:
            first = start + 3
            legal_scores = scores[first - 1 : end - 3]
            cuts.insert(at + 1, first + int(np.argmin(legal_scores)))
        else:
            at += 1
    return cuts


def meeting_id_date(meeting_id: str) -> str | None:
    """The date at the start of a meeting id: the stored date when the reader found none."""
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


DEFAULT_SETTINGS = LayerSettings()


def _unit_mean(vectors: np.ndarray) -> np.ndarray:
    """Mean of the vectors scaled to unit length; a zero mean stays zero (LAY-006)."""
    mean = np.asarray(vectors).mean(axis=0)
    norm = np.linalg.norm(mean)
    return mean / norm if norm != 0 else mean


def build_meeting_layers(
    meeting_id: str,
    transcript: Transcript,
    embedder: HashEmbedder | Model2VecEmbedder | OpenAIEmbedder,
    settings: LayerSettings = DEFAULT_SETTINGS,
    stored: StoredLayers = NO_STORED_LAYERS,
) -> MeetingLayers:
    """Build all linked layers and keyword rows for a single transcript.

    Records are sorted by start only when every kept utterance has a time. With any untimed
    utterance the source order is kept, because no time can place it (ING-002). Exactly
    three embed calls are made, in the order utterances, windows, meeting.
    """
    kept = [u for u in transcript.utterances if u.text.strip()]
    rows = list(enumerate(kept, 1))
    if all(u.start_seconds is not None for u in kept):
        rows.sort(key=lambda row: row[1].start_seconds)
    if not rows:
        raise ValueError(f"Transcript {meeting_id!r} has no nonblank utterances")

    utterance_ids = [f"{meeting_id}#u{pos:04}" for pos, _ in rows]
    utterance_vectors = embedder.embed([u.text for _, u in rows])

    title = transcript.title or meeting_id
    # SRC-008: the reader's date (header, then file name, then Drive time) wins. A
    # transcript built by hand has no date, so the meeting id prefix is the fallback.
    meeting_date = (
        transcript.date.isoformat() if transcript.date is not None else meeting_id_date(meeting_id)
    )
    windows = build_windows(
        [Record(index, u.speaker, u.text) for index, (_, u) in enumerate(rows)],
        max_tokens=settings.window_max_tokens,
        overlap_max_tokens=settings.overlap_max_tokens,
    )
    window_ids = [f"{meeting_id}#w{number:04}" for number in range(1, len(windows) + 1)]
    window_speakers = [
        list(dict.fromkeys(rows[index][1].speaker for index in window.records))
        for window in windows
    ]
    cuts = None
    titles = [None] * len(windows)
    if stored.segments:
        record = {pos: index for index, (pos, _) in enumerate(rows)}
        cuts = _stored_cuts(
            [(record[position], number) for (position, number), _ in stored.segments],
            window_places([window.records[0] for window in windows]),
        )
        for (_, segment_title), (start, end) in zip(stored.segments, pairwise(cuts), strict=True):
            titles[start:end] = [segment_title] * (end - start)
    headers = [
        window_header(title, meeting_date, speakers, segment_title=segment_title)
        for speakers, segment_title in zip(window_speakers, titles, strict=True)
    ]
    window_vectors = embedder.embed(
        [f"{header}\n{window.text}" for header, window in zip(headers, windows, strict=True)]
    )

    if cuts is None:
        cuts = (
            _boundaries(_gap_scores(window_vectors), settings.segment_max_windows)
            if len(windows) >= 6
            else [0, len(windows)]
        )
    segment_ids = [f"{meeting_id}#s{number:02}" for number in range(1, len(cuts))]
    window_segment = [""] * len(windows)
    for segment_id, (start, end) in zip(segment_ids, pairwise(cuts), strict=True):
        window_segment[start:end] = [segment_id] * (end - start)
    # An utterance belongs to the segment of the first window that holds it (LAY-006).
    cited_by: list[list[int]] = [[] for _ in rows]
    for number, window in enumerate(windows):
        for index in window.records:
            cited_by[index].append(number)

    utterances = [
        UtteranceItem(
            utterance_id=utterance_ids[index],
            meeting_id=meeting_id,
            segment_id=window_segment[cited_by[index][0]],
            window_ids=[window_ids[number] for number in cited_by[index]],
            position=pos,
            speaker=u.speaker,
            start_seconds=u.start_seconds,
            end_seconds=u.end_seconds,
            source_line=u.source_line,
            text=u.text,
            text_original=u.text_original,
            language=u.language,
            embedding=vector,
        )
        for index, ((pos, u), vector) in enumerate(zip(rows, utterance_vectors, strict=True))
    ]
    window_items = [
        WindowItem(
            window_id=window_ids[number],
            meeting_id=meeting_id,
            segment_id=window_segment[number],
            position=number + 1,
            first_utterance=utterance_ids[window.records[0]],
            last_utterance=utterance_ids[window.records[-1]],
            start_seconds=rows[window.records[0]][1].start_seconds,
            speakers=window_speakers[number],
            header=headers[number],
            text=window.text,
            embedding=window_vectors[number],
        )
        for number, window in enumerate(windows)
    ]
    owners: dict[str, list[UtteranceItem]] = {segment_id: [] for segment_id in segment_ids}
    for item in utterances:
        owners[item.segment_id].append(item)
    segments = []
    for number, (segment_id, (start, end)) in enumerate(
        zip(segment_ids, pairwise(cuts), strict=True), 1
    ):
        owned = owners[segment_id]
        # D-11: a segment made only of pieces of a long turn owns no utterance.
        speakers = (
            [item.speaker for item in owned]
            if owned
            else [speaker for item in window_items[start:end] for speaker in item.speakers]
        )
        segments.append(
            SegmentItem(
                segment_id=segment_id,
                meeting_id=meeting_id,
                position=number,
                start_seconds=owned[0].start_seconds if owned else None,
                last_start_seconds=owned[-1].start_seconds if owned else None,
                speakers=list(dict.fromkeys(speakers)),
                window_ids=window_ids[start:end],
                utterance_ids=[item.utterance_id for item in owned],
                text=" ".join(item.text for item in owned),
                embedding=_unit_mean(window_vectors[start:end]),
            )
        )

    summary = _extractive_summary(utterances) if stored.summary is None else stored.summary
    timed = [item.start_seconds for item in utterances if item.start_seconds is not None]
    meeting = MeetingItem(
        meeting_id=meeting_id,
        title=title,
        date=meeting_date,
        participants=list(dict.fromkeys(item.speaker for item in utterances)),
        # D-13 (LAY-003): the start of the last utterance in record order that has a time.
        duration_seconds=timed[-1] if timed else None,
        summary=summary,
        metadata=list(transcript.header),
        segment_ids=segment_ids,
        embedding=embedder.embed([f"{title}. {summary}"])[0],
    )

    def keywords(item: UtteranceItem) -> str:
        if item.text_original and item.text_original != item.text:
            return f"{item.text}\n{item.text_original}"
        return item.text

    keyword_texts = [
        *(("utterance", item.utterance_id, keywords(item)) for item in utterances),
        *(("window", item.window_id, f"{item.header}\n{item.text}") for item in window_items),
        *(("segment", item.segment_id, item.text) for item in segments),
        ("meeting", meeting_id, f"{title}\n{summary}"),
    ]
    terms = []
    term_docs = []
    for item_type, item_id, text in keyword_texts:
        rows_of_item, length = term_rows(item_type, item_id, text)
        terms.extend(rows_of_item)
        term_docs.append((item_type, item_id, length))
    return MeetingLayers(utterances, window_items, segments, meeting, terms, term_docs)
