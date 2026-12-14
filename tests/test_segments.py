"""LAY-006 topic segments over windows on meetings with many windows, and D-11.

The requirement text is in openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md.
The expected values are written by hand from the LAY-006 rule. Checks already in
tests/test_layers.py (the one-segment sample meetings, `_gap_scores` and `_boundaries` unit
cases) are not repeated here.
"""

from pathlib import Path

import duckdb
import numpy as np
import pytest

from mnv.embeddings import get_embedder
from mnv.ingest import Transcript, Utterance, read_transcript
from mnv.layers import build_meeting_layers
from mnv.store import STORE_FILE, ingest
from mnv.windows import LayerSettings

TOPICS = Path(__file__).resolve().parent / "fixtures" / "topics.txt"


def assert_exact_cover(segments, window_ids, utterance_ids):
    """LAY-006 "Segments cover the meeting": every id once, in order."""
    assert [w for s in segments for w in s.window_ids] == window_ids
    assert [u for s in segments for u in s.utterance_ids] == utterance_ids


def test_three_topics_segment_at_topic_starts():
    """LAY-006 "Three topics": 3 topics of 8 windows each give 3 segments at the topic starts."""
    layers = build_meeting_layers("topics", read_transcript(TOPICS), get_embedder("hash"))

    assert len(layers.windows) == 24
    assert [s.window_ids[0] for s in layers.segments] == [
        "topics#w0001", "topics#w0009", "topics#w0017",
    ]
    assert [s.segment_id for s in layers.segments] == ["topics#s01", "topics#s02", "topics#s03"]
    assert_exact_cover(
        layers.segments,
        [w.window_id for w in layers.windows],
        [u.utterance_id for u in layers.utterances],
    )


def test_long_segment_split_at_segment_max_windows():
    """LAY-006 "Long segments are split" on 20 equal windows.

    Equal windows tie every gap score, so no gap is below the threshold and only the long-segment
    rule cuts. Each split takes the smallest legal gap: [0, 20] -> [0, 3, 20] -> [0, 3, 6, 20].
    A segment of exactly `segment_max_windows` windows is not split.
    """
    text = " ".join(["billing"] * 150)  # 150 tokens: one speakerless utterance per window
    transcript = Transcript(None, [Utterance(None, i, text) for i in range(20)])
    backend = get_embedder("hash")

    layers = build_meeting_layers("m", transcript, backend)
    assert len(layers.windows) == 20
    assert [s.window_ids[0] for s in layers.segments] == ["m#w0001", "m#w0004", "m#w0007"]
    assert_exact_cover(
        layers.segments,
        [w.window_id for w in layers.windows],
        [u.utterance_id for u in layers.utterances],
    )

    one = build_meeting_layers("m", transcript, backend, LayerSettings(segment_max_windows=20))
    assert [s.window_ids for s in one.segments] == [[f"m#w{n:04}" for n in range(1, 21)]]


def _unit_mean(vectors):
    mean = np.mean(np.asarray(vectors, dtype=np.float64), axis=0)
    norm = np.linalg.norm(mean)
    return mean / norm if norm else mean


@pytest.mark.parametrize(("words", "windows"), [(1200, 6), (3200, 16)])
def test_speakerless_long_turn_segments(tmp_path, words, windows):
    """D-11: segments made only of pieces of one long turn own no utterance.

    One speakerless utterance of `words` tokens is split into pieces of 200 tokens (LAY-004).
    The utterance belongs to the segment of its first window; every later segment has
    `utterance_ids` [], empty text, NULL times, the speakers of its windows and the unit mean
    of its window vectors as embedding. 3,200 tokens give 16 windows, so the 15-window limit
    forces at least one such segment.
    """
    source = tmp_path / "long.txt"
    source.write_text(" ".join(f"w{n:04}" for n in range(1, words + 1)) + "\n", encoding="utf-8")
    store = tmp_path / "store"

    ingest(source, store, "hash")

    with duckdb.connect(str(store / STORE_FILE), read_only=True) as conn:
        window_rows = conn.execute(
            "SELECT window_id, speakers, embedding FROM windows ORDER BY position"
        ).fetchall()
        segment_rows = conn.execute(
            "SELECT window_ids, utterance_ids, text, start_seconds, last_start_seconds, speakers,"
            " embedding FROM segments ORDER BY position"
        ).fetchall()
        utterance_ids = [
            row[0] for row in conn.execute("SELECT utterance_id FROM utterances").fetchall()
        ]

    window_ids = [row[0] for row in window_rows]
    assert window_ids == [f"long#w{n:04}" for n in range(1, windows + 1)]
    assert utterance_ids == ["long#u0001"]
    assert [w for row in segment_rows for w in row[0]] == window_ids
    assert [u for row in segment_rows for u in row[1]] == ["long#u0001"]
    assert segment_rows[0][1] == ["long#u0001"]

    window_of = {row[0]: row for row in window_rows}
    empty = [row for row in segment_rows if not row[1]]
    for ids, owned, text, start, last_start, speakers, embedding in empty:
        assert (owned, text, start, last_start) == ([], "", None, None)
        assert speakers == [None]
        assert speakers == list(dict.fromkeys(s for w in ids for s in window_of[w][1]))
        np.testing.assert_allclose(
            embedding, _unit_mean([window_of[w][2] for w in ids]), rtol=1e-6, atol=1e-6
        )
    # Both sizes give at least one segment that owns no utterance (D-11).
    assert len(segment_rows) >= 2
    assert empty
