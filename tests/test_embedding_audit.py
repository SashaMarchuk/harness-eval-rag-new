import argparse
import json
import shlex
import subprocess
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from mnv import semantic, store

BENCH = Path("tests/eval/bench")


def test_decisions_match_paired_bounds(monkeypatch):
    monkeypatch.syspath_prepend("bench")
    from embedding_decision import CANDIDATES, qualifies, winner

    audit = Path("docs/audit/embeddings.md").read_text()
    results = json.loads(Path("docs/audit/embedding-decision.json").read_text())
    assert set(results) == {"english", "multilingual"}
    for mode, report in results.items():
        rows = report["rows"]
        assert rows.keys() == CANDIDATES.keys()
        chosen = winner(mode, rows)
        assert report["winner"] == chosen
        section = audit.split(f"### {mode.capitalize()} mode", 1)[1].split("### ", 1)[0]
        assert f"Decision: {CANDIDATES[chosen][0].split('/')[1]}" in section
        for name, scores in rows.items():
            model = CANDIDATES[name][0].split("/")[1]
            line, = [line for line in section.splitlines() if line.startswith(f"| {model} |")]
            verdict = "baseline" if name == "current" else "yes" if qualifies(mode, scores) else "no"
            assert line.endswith(f"| {verdict} |")
            for group, values in scores.items():
                gain = values["recall"] - rows["current"][group]["recall"]
                assert values["gain"] == pytest.approx(gain)
                assert values["lower"] <= gain <= values["upper"]
                assert f"{values['recall']:.3f}" in section
            assert "cross-language" in scores and "QMSum" in scores


def test_loading_adapters_defers_model_imports_until_build():
    probe = """
import argparse
import sys

sys.path.insert(0, "bench")
import run

for name in ("current", "potion_base_32m", "potion_retrieval_32m", "potion_multilingual_128m"):
    args = argparse.Namespace(area="embeddings", candidate=name)
    run.load_adapter(args, argparse.ArgumentParser())
    assert "huggingface_hub" not in sys.modules, name
    assert "model2vec" not in sys.modules, name
"""
    subprocess.run([sys.executable, "-c", probe], check=True)


def test_candidate_reproduction_commands():
    dependencies = tomllib.loads(Path("pyproject.toml").read_text())["project"]["dependencies"]
    package = next(dep for dep in dependencies if dep.startswith("model2vec=="))
    lines = Path("docs/audit/embeddings.md").read_text().splitlines()
    commands = [shlex.split(line) for line in lines if "bench/run.py --area embeddings" in line]
    for result in Path("bench/results/embeddings").glob("potion_*.json"):
        command, = [args for args in commands if result.stem in args]
        assert command[:5] == ["uv", "run", "--with", package, "python"]
        assert command[-2:] == [">", str(result)]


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
    # A warm adapter can still serve queries after the snapshot becomes unavailable.
    assert adapter.query(gold[0]["query"]) == hits
    cold = type(adapter)()
    cold.name = adapter.name
    cold.stores = adapter.stores
    cold.filters = adapter.filters
    cold.role = adapter.role
    cold.settings = adapter.settings
    with pytest.raises(FileNotFoundError):
        cold.query("missing")
    with pytest.raises(FileNotFoundError):
        cold.build(meetings, tmp_path / "missing")
    assert original == (store.select_embedder, store.get_embedder, semantic.get_embedder,
                        semantic._BACKENDS)


@pytest.mark.parametrize("name", [
    "current", "potion_retrieval_32m", "potion_base_32m", "potion_multilingual_128m",
])
def test_saved_measurements(name):
    from mnv.retrieval_eval import aggregate, read_gold

    report = json.loads(Path(f"bench/results/embeddings/{name}.json").read_text())
    gold = read_gold(BENCH / "retrieval-gold.jsonl")
    scores = {row["qid"]: row["metrics"] for row in report["rows"]}
    assert len(scores) == len(report["rows"]) == report["n"] == len(gold) == 240
    assert scores.keys() == {row["qid"] for row in gold}
    keys = {"recall@5", "recall@10", "mrr@10", "ndcg@10"}
    assert all(row.keys() == keys for row in scores.values())
    assert aggregate(scores.values()) == (report["metrics"], report["excluded"])
    assert report["excluded"] == dict.fromkeys(keys, 0)
    tags = {tag for row in gold for tag in row["tags"]}
    assert report["tags"].keys() == tags
    for tag in tags:
        members = [scores[row["qid"]] for row in gold if tag in row["tags"]]
        assert aggregate(members)[0] == report["tags"][tag]
    costs = report["costs"]
    assert costs.keys() == {
        "build_seconds", "query_p50_ms", "query_p95_ms", "peak_rss_bytes",
        "index_bytes", "extra_bytes",
    }
    assert costs["extra_bytes"] == 0
    assert all(np.isfinite(value) and value >= 0 for value in costs.values())
    if name == "current":
        baseline = json.loads(Path("docs/audit/baseline.json").read_text())["default"]
        assert report["metrics"] == {key: baseline["metrics"][key] for key in keys}
