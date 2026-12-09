from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def offline_embedder(request, monkeypatch):
    if request.node.get_closest_marker("model") is None:
        monkeypatch.setenv("MNV_EMBEDDER", "hash")
        monkeypatch.setenv("HF_HUB_OFFLINE", "1")


@pytest.fixture
def retrieval_store(tmp_path):
    from mnv.store import ingest

    data = Path(__file__).resolve().parents[1] / "data"
    store = tmp_path / "index"
    ingest(data, store, "hash")
    return store
