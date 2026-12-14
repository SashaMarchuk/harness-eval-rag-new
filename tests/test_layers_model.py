"""LAY-006 "The sample meetings" under the real model2vec embedder (cached weights only)."""

from pathlib import Path

import pytest

from mnv.embeddings import get_embedder
from mnv.ingest import read_transcript
from mnv.layers import build_meeting_layers


@pytest.mark.model
def test_sample_meeting_model_segments():
    path = Path(__file__).resolve().parents[1] / "data/2026-11-03-weekly-sync.txt"
    backend = get_embedder("model2vec", local_files_only=True)
    layers = build_meeting_layers(path.stem, read_transcript(path), backend)
    assert [w.window_id for w in layers.windows] == ["2026-11-03-weekly-sync#w0001"]
    (segment,) = layers.segments
    assert segment.segment_id == "2026-11-03-weekly-sync#s01"
    assert segment.utterance_ids == [
        f"2026-11-03-weekly-sync#u{n:04}" for n in range(1, 14)
    ]
