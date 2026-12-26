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
