import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from mnv import semantic, store

BENCH = Path("tests/eval/bench")


@pytest.mark.parametrize("candidate,width", [
    ("potion_retrieval_32m", 32),
    ("potion_base_32m", 64),
    ("potion_multilingual_128m", 128),
])
def test_local_encoder(monkeypatch, tmp_path, candidate, width):
    monkeypatch.syspath_prepend("bench")
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    import run
    from candidates.embeddings.static import Encoder

    calls = []

    class Fake:
        dim = width

        def encode(self, texts):
            calls.append(texts)
            return np.ones((len(texts), width))

    def snapshot(**options):
        assert options["local_files_only"]
        assert len(options["revision"]) == 40
        return str(tmp_path)

    def load(path, *, force_download):
        assert not force_download and path == str(tmp_path)
        return Fake()

    monkeypatch.setattr("huggingface_hub.snapshot_download", snapshot)
    monkeypatch.setattr("model2vec.StaticModel.from_pretrained", load)
    args = SimpleNamespace(area="embeddings", candidate=candidate)
    adapter, packages = run.load_adapter(args, argparse.ArgumentParser())
    encoder = Encoder(adapter.model, adapter.revision)
    vectors = encoder.embed(["", "hello"])
    assert vectors.shape == (2, width) and vectors.dtype == np.float32
    assert not vectors[0].any()
    assert np.linalg.norm(vectors[1]) == pytest.approx(1)
    gold = run.read_gold(BENCH / "retrieval-gold.jsonl")[:1]
    meetings = BENCH / "meetings"
    original = (store.select_embedder, store.get_embedder, semantic.get_embedder,
                semantic._BACKENDS.copy())
    report = run.evaluate(adapter, meetings, tmp_path / "index", gold, packages)
    assert any(len(batch) > 1 for batch in calls)
    assert calls[-1] == [gold[0]["query"]]
    hits = adapter.query(gold[0]["query"])
    assert len(hits) == 10
    assert run.score(gold[0]["relevant"], hits, (5, 10))["recall@5"] == report["metrics"]["recall@5"]
    args.candidate = "current"
    reference, packages = run.load_adapter(args, argparse.ArgumentParser())
    baseline = run.evaluate(reference, meetings, tmp_path / "hash", gold, packages)
    from compare import compare
    assert "recall@5" in compare(json.loads(json.dumps(baseline)), json.loads(json.dumps(report)))

    def missing(**options):
        raise FileNotFoundError

    monkeypatch.setattr("huggingface_hub.snapshot_download", missing)
    with pytest.raises(FileNotFoundError):
        adapter.query("missing")
    with pytest.raises(FileNotFoundError):
        adapter.build(meetings, tmp_path / "missing")
    assert original == (store.select_embedder, store.get_embedder, semantic.get_embedder,
                        semantic._BACKENDS)
