import pytest


@pytest.fixture(autouse=True)
def offline_embedder(request, monkeypatch):
    if request.node.get_closest_marker("model") is None:
        monkeypatch.setenv("MNV_EMBEDDER", "hash")
        monkeypatch.setenv("HF_HUB_OFFLINE", "1")
