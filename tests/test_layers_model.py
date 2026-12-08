from pathlib import Path

import pytest

from mnv.embeddings import get_embedder
from mnv.ingest import read_transcript
from mnv.layers import build_layers


@pytest.mark.model
def test_weekly_sync_model_segments():
    path = Path(__file__).resolve().parents[1] / "data/2026-11-03-weekly-sync.txt"
    backend = get_embedder("model2vec", local_files_only=True)
    _, segments = build_layers(path.stem, read_transcript(path), backend)
    assert [s.start_seconds for s in segments] == [5, 130, 220]
