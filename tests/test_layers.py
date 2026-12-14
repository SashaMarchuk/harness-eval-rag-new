"""LAY-001, LAY-004 to LAY-006 layer items (store format 2).

The requirement text is in openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md.
"""

from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest

from mnv.embeddings import get_embedder
from mnv.ingest import Transcript, Utterance, read_transcript
from mnv.layers import _boundaries, _gap_scores, build_meeting_layers
from mnv.windows import LayerSettings, unit_text, window_header


def unit_mean(vectors):
    mean = np.mean(vectors, axis=0)
    norm = np.linalg.norm(mean)
    return mean / norm if norm else mean


def assert_records(meeting, transcript, backend, layers):
    """Check every LAY-001, LAY-005 and LAY-006 invariant of one meeting's layers."""
    items, windows, segments = layers.utterances, layers.windows, layers.segments
    kept = [u for u in transcript.utterances if u.text.strip()]
    ordered = list(enumerate(kept, 1))
    if all(u.start_seconds is not None for u in kept):
        ordered.sort(key=lambda pair: pair[1].start_seconds)
    assert len(items) == len(ordered)
    for item, (position, source) in zip(items, ordered, strict=True):
        assert item.utterance_id == f"{meeting}#u{position:04}"
        assert item.position == position
        assert item.meeting_id == meeting
        assert (item.speaker, item.start_seconds, item.end_seconds, item.text) == (
            source.speaker,
            source.start_seconds,
            source.end_seconds,
            source.text,
        )
        np.testing.assert_allclose(item.embedding, backend.embed([source.text])[0])

    # Windows: ids in order, contiguous records, LAY-005 text, header and embedding.
    index_of = {item.utterance_id: index for index, item in enumerate(items)}
    title, date = layers.meeting.title, layers.meeting.date
    cited = [[] for _ in items]
    previous_first = -1
    for number, window in enumerate(windows, 1):
        assert window.window_id == f"{meeting}#w{number:04}"
        assert window.position == number
        assert window.meeting_id == meeting
        first, last = index_of[window.first_utterance], index_of[window.last_utterance]
        assert previous_first < first <= last
        previous_first = first
        members = items[first : last + 1]
        assert window.text == " ".join(unit_text(i.speaker, i.text) for i in members)
        assert window.speakers == list(dict.fromkeys(i.speaker for i in members))
        assert window.header == window_header(title, date, window.speakers)
        assert window.start_seconds == members[0].start_seconds
        np.testing.assert_allclose(
            window.embedding, backend.embed([f"{window.header}\n{window.text}"])[0]
        )
        for index in range(first, last + 1):
            cited[index].append(window.window_id)
    assert all(cited), "every utterance is in a window"
    assert [item.window_ids for item in items] == cited

    # Segments cover every window and every utterance exactly once, in order (LAY-006).
    assert [wid for s in segments for wid in s.window_ids] == [w.window_id for w in windows]
    assert [uid for s in segments for uid in s.utterance_ids] == [i.utterance_id for i in items]
    window_by_id = {window.window_id: window for window in windows}
    by_id = {item.utterance_id: item for item in items}
    for pos, segment in enumerate(segments, 1):
        assert segment.position == pos
        assert segment.segment_id == f"{meeting}#s{pos:02}"
        assert segment.meeting_id == meeting
        assert all(window_by_id[wid].segment_id == segment.segment_id for wid in segment.window_ids)
        members = [by_id[uid] for uid in segment.utterance_ids]
        assert members, "no segment here is made only of pieces of a long turn"
        # An utterance belongs to the segment of the first window that holds it.
        assert all(
            window_by_id[i.window_ids[0]].segment_id == segment.segment_id for i in members
        )
        assert all(item.segment_id == segment.segment_id for item in members)
        assert segment.speakers == list(dict.fromkeys(i.speaker for i in members))
        assert segment.start_seconds == members[0].start_seconds
        assert segment.last_start_seconds == members[-1].start_seconds
        assert segment.text == " ".join(i.text for i in members)
        window_vectors = [window_by_id[wid].embedding for wid in segment.window_ids]
        np.testing.assert_allclose(segment.embedding, unit_mean(window_vectors), atol=1e-6)
    assert layers.meeting.segment_ids == [s.segment_id for s in segments]


def test_short_transcript_layers(tmp_path):
    path = tmp_path / "short.txt"
    path.write_text("[00:00:02] Ana: tea\n[00:00:01] Mo: jam\n[00:00:02] Mo: bread\n")
    transcript = read_transcript(path)
    backend = get_embedder("hash")
    layers = build_meeting_layers(path.stem, transcript, backend)
    assert len(layers.windows) == 1
    assert len(layers.segments) == 1
    assert layers.windows[0].text == "Mo: jam Ana: tea Mo: bread"
    assert_records(path.stem, transcript, backend, layers)


@pytest.mark.parametrize("texts", [[], [" ", "\t"]], ids=["empty", "whitespace-only"])
def test_no_kept_utterances_rejected_before_embedding(texts):
    transcript = Transcript(None, [Utterance("Mo", i, t) for i, t in enumerate(texts)])
    backend = Mock(spec=get_embedder("hash"))
    with pytest.raises(ValueError, match="no nonblank utterances"):
        build_meeting_layers("m", transcript, backend)
    backend.embed.assert_not_called()


def test_whitespace_only_utterance_is_skipped():
    """LAY-001 "Empty utterances are skipped"."""
    transcript = Transcript(
        None, [Utterance("Mo", 1, "first"), Utterance("Mo", 2, "   "), Utterance("Mo", 3, "last")]
    )
    layers = build_meeting_layers("m", transcript, get_embedder("hash"))
    assert [item.utterance_id for item in layers.utterances] == ["m#u0001", "m#u0002"]
    assert [item.text for item in layers.utterances] == ["first", "last"]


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
    layers = build_meeting_layers("m", transcript, backend)
    assert len(layers.segments) == 1
    assert_records("m", transcript, backend, layers)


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
    assert _boundaries(np.array(scores), max_windows=15) == expected


@pytest.mark.parametrize(
    ("max_windows", "dips", "expected"),
    [
        pytest.param(9, {4: 0.9}, [0, 9], id="exactly-max-windows-not-split"),
        pytest.param(8, {4: 0.9}, [0, 5, 9], id="one-more-split-at-lowest-legal-gap"),
        pytest.param(8, {3: 0.9, 4: 0.9}, [0, 4, 9], id="tie-takes-smaller-gap"),
    ],
)
def test_long_segment_split(max_windows, dips, expected):
    """LAY-006 "Long segments are split" with the `max_windows` argument."""
    scores = np.ones(8)  # 9 windows
    scores[0] = -1  # The lowest gap, but it would leave 1 window before it.
    for index, value in dips.items():
        scores[index] = value
    assert _boundaries(scores, max_windows) == expected


def test_long_segment_split_repeats_at_lowest_legal_gap():
    scores = np.ones(18)
    scores[0] = -1  # Below threshold but too close to the start.
    scores[13] = 0.9  # Cut at 14, then split its oversized left side.
    scores[6] = 0.95
    assert _boundaries(scores, max_windows=12) == [0, 7, 14, 19]


DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.mark.parametrize("path", sorted((*DATA.glob("*.txt"), *DATA.glob("*.vtt"))))
def test_sample_records(path):
    """LAY-006 "The sample meetings" and "Segments cover the meeting"."""
    transcript = read_transcript(path)
    backend = get_embedder("hash")
    layers = build_meeting_layers(path.stem, transcript, backend)
    assert_records(path.stem, transcript, backend, layers)
    assert len(layers.windows) < 6
    assert [s.segment_id for s in layers.segments] == [f"{path.stem}#s01"]
    if path.stem == "2026-11-03-weekly-sync":
        items = layers.utterances
        assert len(items) == 13
        assert items[0].utterance_id == "2026-11-03-weekly-sync#u0001"
        assert (items[0].speaker, items[0].start_seconds) == ("Anna", 5)
        assert items[-1].utterance_id == "2026-11-03-weekly-sync#u0013"
        assert items[-1].start_seconds == 260


def speakerless(count, words=120):
    """`count` speakerless turns of `words` tokens each: one turn per window."""
    return Transcript(None, [Utterance(None, i, " ".join(["billing"] * words)) for i in range(count)])


@pytest.mark.parametrize(
    ("count", "settings", "lengths"),
    [
        (15, LayerSettings(), [15]),
        (16, LayerSettings(), [3, 13]),
        (19, LayerSettings(), [3, 3, 13]),
        (7, LayerSettings(segment_max_windows=6), [3, 4]),
    ],
)
def test_long_meeting(count, settings, lengths):
    """Equal windows have no similarity dip, so only the long-segment limit splits them."""
    transcript = speakerless(count)
    backend = get_embedder("hash")
    layers = build_meeting_layers("long", transcript, backend, settings)
    assert len(layers.windows) == count
    assert [len(s.window_ids) for s in layers.segments] == lengths
    assert [len(s.utterance_ids) for s in layers.segments] == lengths
    assert_records("long", transcript, backend, layers)


def test_overlap_turn_is_cited_by_both_windows():
    """LAY-004 "Overlap rule" through the layer build: the short turn opens the next window."""
    long_words = " ".join(f"w{i}" for i in range(99))  # 100 tokens with `Ana: `
    transcript = Transcript(None, [
        Utterance("Ana", 1, long_words),
        Utterance("Mo", 2, "one two three four five six seven eight nine"),  # 10 tokens
        Utterance("Ana", 3, long_words),
    ])
    backend = get_embedder("hash")
    layers = build_meeting_layers("m", transcript, backend)
    assert [item.window_ids for item in layers.utterances] == [
        ["m#w0001"], ["m#w0001", "m#w0002"], ["m#w0002"],
    ]
    assert layers.utterances[1].segment_id == "m#s01"
    assert_records("m", transcript, backend, layers)


def test_any_untimed_utterance_keeps_source_order():
    """ING-002: an untimed utterance has no place in time, so the source order is kept."""
    transcript = Transcript(None, [
        Utterance("Ana", 30, "later"),
        Utterance(None, None, "untimed"),
        Utterance("Mo", 5, "earlier"),
    ])
    backend = get_embedder("hash")
    layers = build_meeting_layers("m", transcript, backend)
    assert [(i.position, i.speaker, i.start_seconds) for i in layers.utterances] == [
        (1, "Ana", 30), (2, None, None), (3, "Mo", 5),
    ]
    assert [(s.start_seconds, s.last_start_seconds, s.speakers) for s in layers.segments] == [
        (30, 5, ["Ana", None, "Mo"])
    ]
    assert_records("m", transcript, backend, layers)
