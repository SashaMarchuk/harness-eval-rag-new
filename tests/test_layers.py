from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest

from mnv.embeddings import get_embedder
from mnv.ingest import Transcript, Utterance, read_transcript
from mnv.layers import _boundaries, _gap_scores, build_layers


def assert_records(meeting, transcript, backend, items, segments):
    kept = [u for u in transcript.utterances if u.text.strip()]
    ordered = sorted(enumerate(kept, 1), key=lambda pair: pair[1].start_seconds)
    assert len(items) == len(ordered)
    for item, (position, source) in zip(items, ordered, strict=True):
        assert item.utterance_id == f"{meeting}#u{position:04}"
        assert item.position == position
        assert item.meeting_id == meeting
        assert (item.speaker, item.start_seconds, item.text) == (
            source.speaker,
            source.start_seconds,
            source.text,
        )
        np.testing.assert_allclose(item.embedding, backend.embed([source.text])[0])

    assert [uid for s in segments for uid in s.utterance_ids] == [i.utterance_id for i in items]
    by_id = {item.utterance_id: item for item in items}
    for pos, segment in enumerate(segments, 1):
        members = [by_id[uid] for uid in segment.utterance_ids]
        assert segment.position == pos
        assert segment.segment_id == f"{meeting}#s{pos:02}"
        assert segment.meeting_id == meeting
        assert all(item.segment_id == segment.segment_id for item in members)
        assert segment.speakers == list(dict.fromkeys(i.speaker for i in members))
        assert segment.start_seconds == members[0].start_seconds
        assert segment.last_start_seconds == members[-1].start_seconds
        assert segment.text == " ".join(i.text for i in members)
        np.testing.assert_allclose(segment.embedding, backend.embed([segment.text])[0])


def test_short_transcript_layers(tmp_path):
    path = tmp_path / "short.txt"
    path.write_text("[00:00:02] Ana: tea\n[00:00:01] Mo: jam\n[00:00:02] Mo: bread\n")
    transcript = read_transcript(path)
    backend = get_embedder("hash")
    items, segments = build_layers(path.stem, transcript, backend)
    assert len(segments) == 1
    assert_records(path.stem, transcript, backend, items, segments)


@pytest.mark.parametrize("texts", [[], [" ", "\t"]], ids=["empty", "whitespace-only"])
def test_no_kept_utterances_rejected_before_embedding(texts):
    transcript = Transcript(None, [Utterance("Mo", i, t) for i, t in enumerate(texts)])
    backend = Mock(spec=get_embedder("hash"))
    with pytest.raises(ValueError, match="no nonblank utterances"):
        build_layers("m", transcript, backend)
    backend.embed.assert_not_called()


@pytest.mark.parametrize(
    "texts",
    [
        ["the"],
        [" hi ", "   ", "the"],
        ["red", "blue", "cyan"],
        ["red", "blue", "cyan", "price"],
        ["red", "blue", "cyan", "price", "refund"],
    ],
)
def test_filter_and_short_meetings(texts):
    transcript = Transcript(None, [Utterance("Mo", 7 + 3 * i, t) for i, t in enumerate(texts)])
    backend = get_embedder("hash")
    items, segments = build_layers("m", transcript, backend)
    assert len(segments) == 1
    assert_records("m", transcript, backend, items, segments)


def test_gap_scores():
    vectors = np.array([[1, 0], [0, 1], [0, -1], [0, 0], [0, -1]], dtype=float)
    original = vectors.copy()
    np.testing.assert_allclose(_gap_scores(vectors), [0, -1 / np.sqrt(2), 0, 1])
    np.testing.assert_array_equal(vectors, original)


@pytest.mark.parametrize(
    ("scores", "expected"),
    [
        ([0, 1, 1, 3, 4], [0, 3, 6]),  # Only the population deviation admits gap 3.
        ([0, 0, 0, 0, 5], [0, 6]),  # Exactly on the cutoff.
        ([1, 1, 0, -1, 1, 1], [0, 4, 7]),
        ([1, 1, -1, -1, 1, 1], [0, 3, 7]),
    ],
)
def test_boundaries(scores, expected):
    assert _boundaries(np.array(scores)) == expected


DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.mark.parametrize("path", sorted((*DATA.glob("*.txt"), *DATA.glob("*.vtt"))))
def test_sample_records(path):
    transcript = read_transcript(path)
    backend = get_embedder("hash")
    items, segments = build_layers(path.stem, transcript, backend)
    assert_records(path.stem, transcript, backend, items, segments)
    if path.stem == "2026-11-03-weekly-sync":
        assert len(items) == 13
        assert items[0].utterance_id == "2026-11-03-weekly-sync#u0001"
        assert (items[0].speaker, items[0].start_seconds) == ("Anna", 5)
        assert items[-1].utterance_id == "2026-11-03-weekly-sync#u0013"
        assert items[-1].start_seconds == 260
        assert [s.start_seconds for s in segments] == [5, 155, 220]
    elif path.stem == "2026-11-17-incident-retro":
        assert [s.segment_id for s in segments] == ["2026-11-17-incident-retro#s01"]
        assert len(segments[0].utterance_ids) == 6


@pytest.mark.parametrize(("count", "lengths"), [(12, [12]), (13, [3, 10]), (16, [3, 3, 10])])
def test_long_meeting(count, lengths):
    transcript = Transcript(None, [Utterance("Ana", i, "billing") for i in range(count)])
    backend = get_embedder("hash")
    items, segments = build_layers("long", transcript, backend)
    assert [len(s.utterance_ids) for s in segments] == lengths
    assert_records("long", transcript, backend, items, segments)


def test_long_meeting_chooses_lowest_legal_gap():
    scores = np.ones(18)
    scores[0] = -1  # Below threshold but too close to the start.
    scores[13] = 0.9  # Cut at 14, then split its oversized left side.
    scores[6] = 0.95
    assert _boundaries(scores) == [0, 7, 14, 19]


def test_any_untimed_utterance_keeps_source_order():
    """ING-002: an untimed utterance has no place in time, so the source order is kept."""
    transcript = Transcript(None, [
        Utterance("Ana", 30, "later"),
        Utterance(None, None, "untimed"),
        Utterance("Mo", 5, "earlier"),
    ])
    items, segments = build_layers("m", transcript, get_embedder("hash"))
    assert [(i.position, i.speaker, i.start_seconds) for i in items] == [
        (1, "Ana", 30), (2, None, None), (3, "Mo", 5),
    ]
    assert [(s.start_seconds, s.last_start_seconds, s.speakers) for s in segments] == [
        (30, 5, ["Ana", None, "Mo"])
    ]
