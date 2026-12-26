from importlib import import_module

import lexical_search
import pytest
from candidates.embeddings.current import Adapter as Reference

convex = import_module("candidates.lexical-fusion.convex")
fts5 = import_module("candidates.lexical-fusion.fts5")


@pytest.fixture
def meetings(tmp_path, monkeypatch):
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    folder = tmp_path / "meetings"
    folder.mkdir()
    (folder / "boat.txt").write_text("Ada: Café Київ ferry ferry.\nBen: Noon.\n")
    (folder / "train.txt").write_text("Ada: Train ferry.\nBen: Evening.\n")
    return folder


def test_spans(meetings, tmp_path):
    reference = Reference()
    shared = lexical_search.Adapter()
    reference.build(meetings, tmp_path / "reference")
    shared.build(meetings, tmp_path / "shared")
    for query in ("ferry", "Київ", "missing", "!!!"):
        assert shared.query(query) == reference.query(query)


def test_fts5(meetings, tmp_path):
    adapter = fts5.Adapter()
    adapter.build(meetings, tmp_path / "index")
    assert adapter.database.stat().st_size > 0
    assert adapter.lexical_scores([]) == {}
    assert adapter.lexical_scores(["missing"]) == {}
    hits = adapter.lexical_scores(["ferry"])
    assert len(hits) == 2
    assert adapter.candidates[max(hits, key=hits.get)].meeting_id == "boat"
    for query in ('"Київ!"', "cafe", "ferry"):
        assert adapter.query(query)[0][0] == "boat"
    assert adapter.query("!!!") == adapter.query("")


def test_fusion():
    adapter = convex.Adapter()
    assert convex.normalized({"a": 5, "b": 5}) == {"a": 1, "b": 1}
    assert convex.normalized({"a": 5, "b": 10, "c": 15}) == {"a": 0, "b": 0.5, "c": 1}
    assert adapter.rank({}, {}) == []
    words = {"b": 3, "x": 0, "y": -1}
    dense = {"a": 1, "c": 1}
    adapter.weight = 0
    assert adapter.rank(words, dense) == ["a", "c", "b"]
    adapter.weight = 1
    assert adapter.rank(words, dense) == ["b", "a", "c"]
    adapter.weight = 0.5
    assert adapter.rank(words, dense) == ["a", "b", "c"]
    assert adapter.rank({}, dense) == ["a", "c"]


def test_tune(meetings, monkeypatch):
    gold = [{"qid": "a", "query": "ferry", "relevant": [
        {"meeting_id": "boat", "first": 1, "last": 1}
    ]}]
    grid, chosen = lexical_search.tune(convex.Adapter(), meetings, gold)
    assert list(grid) == [i / 10 for i in range(11)]
    assert set(grid.values()) == {1}
    assert chosen == 0

    def read_tuning(path):
        assert path == lexical_search.ROOT / "tests/eval/retrieval-gold.jsonl"
        return gold

    monkeypatch.setattr(lexical_search, "read_gold", read_tuning)
    with pytest.raises(SystemExit, match="20 distinct"):
        lexical_search.main()


@pytest.mark.parametrize("name", ["bm25s", "tantivy"])
def test_missing_package(name, monkeypatch, capsys):
    import argparse
    import importlib.util

    import run

    monkeypatch.setattr(importlib.util, "find_spec", lambda module: None)
    args = argparse.Namespace(area="lexical-fusion", candidate=name)
    with pytest.raises(SystemExit, match="2"):
        run.load_adapter(args, argparse.ArgumentParser())
    package = import_module("candidates.lexical-fusion." + name).PACKAGES[name]
    assert f"uv run --with {package}" in capsys.readouterr().err


def test_bm25s_mapping():
    from types import SimpleNamespace

    adapter = import_module("candidates.lexical-fusion.bm25s").Adapter()
    adapter.ids = ["a", "b", "c"]
    adapter.scorer = SimpleNamespace(get_scores=lambda terms: [0, 2, -1])
    assert adapter.lexical_scores(["word"]) == {"b": 2}
    assert adapter.lexical_scores([]) == {}


def eligible(results):
    winners = []
    for name, lower, reduction in results:
        if lower > 0 or (lower > -0.02 and reduction >= 0.30):
            winners.append((-lower, -reduction, name))
    return [name for _, _, name in sorted(winners)]


def test_decision_boundaries():
    assert eligible([("a", 0, 0), ("b", -0.02, 1), ("c", -0.01, 0.299)]) == []
    assert eligible([
        ("z", 0, 0.30), ("b", 0, 0.30), ("a", 0, 0.4), ("q", 0.01, 0)
    ]) == ["q", "a", "b", "z"]


def audit_tables():
    import json
    from pathlib import Path

    import compare
    from run import METRICS

    from mnv.retrieval_eval import aggregate

    root = Path("bench/results/lexical-fusion")
    corpus = Path("tests/eval/bench")
    gold = lexical_search.read_gold(corpus / "retrieval-gold.jsonl")
    languages = {}
    for line in (corpus / "README.md").read_text().splitlines():
        cells = line.split("|")
        if len(cells) == 7:
            languages[cells[1].strip()] = cells[2].strip()
    groups = {}
    for row in gold:
        for tag in row["tags"]:
            groups.setdefault(tag, []).append(row["qid"])
        if "cross-language" in row["tags"]:
            language = languages[row["relevant"][0]["meeting_id"]]
            groups.setdefault(language, []).append(row["qid"])
    assert all(len(groups[lang]) == 18 for lang in ("es", "fr", "de"))
    quality = [
        "| Candidate | Group | N | recall@5 | recall@10 | mrr@10 | ndcg@10 |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    costs = [
        "| Candidate | Build (s) | p50 (ms) | p95 (ms) | Peak RSS (B) | Index (B) | Extra (B) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    comparisons = []
    results = []
    for name in ("current", "fts5", "bm25s", "tantivy", "convex"):
        report = json.loads((root / f"{name}.json").read_text())
        rows = compare.questions(report)
        assert len(rows) == report["n"] == 240 and rows.keys() == {row["qid"] for row in gold}
        assert aggregate(rows.values()) == (report["metrics"], report["excluded"])
        assert not any(report["excluded"].values())
        assert set(report["tags"]) == groups.keys() - {"es", "fr", "de"}
        for tag, ids in [("overall", list(rows)), *sorted(groups.items())]:
            metrics, _ = aggregate([rows[qid] for qid in ids])
            if tag in report["tags"]:
                assert metrics == report["tags"][tag]
            values = " | ".join(f"{metrics[key]:.6f}" for key in METRICS)
            quality.append(f"| {name} | {tag} | {len(ids)} | {values} |")
        cost = report["costs"]
        keys = ("build_seconds", "query_p50_ms", "query_p95_ms",
                "peak_rss_bytes", "index_bytes", "extra_bytes")
        assert cost.keys() == set(keys)
        values = " | ".join(str(round(cost[key], 6)) for key in keys)
        costs.append(f"| {name} | {values} |")
        if name == "current":
            reference = report
            baseline = rows
            continue
        comparisons.append(f"### {name}\n\n```text\n{compare.compare(reference, report)}\n```")
        lower = compare.bootstrap([
            rows[qid]["recall@5"] - baseline[qid]["recall@5"] for qid in sorted(rows)
        ])[1]
        base = reference["costs"]
        reduction = max(1 - cost[key] / base[key] for key in (keys[0], keys[2], keys[3], keys[5])
                        if base[key])
        results.append((name, lower, reduction))
    return "\n".join(quality), "\n".join(costs), "\n\n".join(comparisons), results


def test_audit_report():
    from pathlib import Path

    report = Path("docs/audit/lexical-fusion.md").read_text()
    quality, costs, comparisons, results = audit_tables()
    assert quality in report and costs in report and comparisons in report
    winners = eligible(results)
    decision = f"Replace with {winners[0]}" if winners else "Keep current"
    assert f"**{decision}.**" in report
    assert f"Eligible in order: {', '.join(winners) or 'none'}." in report
