from types import SimpleNamespace

import pytest
from candidates.embeddings import static
from embedding_decision import compare, groups, qualifies, winner


def test_benchmark_cardinalities():
    gold = [{"qid": f"b{i}", "tags": ["cross-language"] if i < 54 else []} for i in range(240)]
    other = [{"qid": f"o{i}", "language": "de"} for i in range(60)]
    real = [{"qid": f"q{i}"} for i in range(481)]
    assert len(groups(gold, other, real)["pool"]) == 114
    for rows in (gold, other, real):
        rows.append({**rows[0], "qid": "extra"})
        with pytest.raises(ValueError, match="wrong question count"):
            groups(gold, other, real)
        rows.pop()
    gold[54]["tags"] = ["cross-language"]
    with pytest.raises(ValueError, match="wrong question count"):
        groups(gold, other, real)


def test_largest_passing_gain_and_fallback():
    results = {
        name: {"pool": {"gain": gain, "lower": gain}, "QMSum": {"lower": lower}}
        for name, gain, lower in (("a", 0.1, 0), ("b", 0.2, 0), ("c", 0.3, -0.03))
    }
    assert winner("multilingual", results) == "b"
    assert winner("multilingual", {"c": results["c"]}) == "current"


@pytest.mark.parametrize(("mode", "first", "real", "passes"), [
    ("multilingual", 0, 0, False),
    ("multilingual", 0.001, -0.03, False),
    ("multilingual", 0.001, -0.029, True),
    ("english", 0, 0, False),
    ("english", 0.001, -0.02, False),
    ("english", 0.001, -0.019, True),
    ("english", -0.02, 0.001, False),
    ("english", -0.019, 0.001, True),
])
def test_strict_bounds(mode, first, real, passes):
    key = "pool" if mode == "multilingual" else "BEN-001"
    rows = {key: {"lower": first}, "QMSum": {"lower": real}, "train": {"lower": 0.001}}
    assert qualifies(mode, rows) is passes


@pytest.mark.parametrize(("lower", "passes"), [(-0.001, False), (0, False), (0.001, True)])
def test_larger_english_candidate_needs_positive_training_bound(lower, passes):
    rows = {"BEN-001": {"lower": 0.008}, "QMSum": {"lower": -0.013}, "train": {"lower": lower}}
    assert qualifies("english", rows) is passes


def test_pool_weights_questions_and_checks_pairs():
    ids = [str(n) for n in range(114)]
    base = dict.fromkeys(ids, 0)
    candidate = {qid: int(n < 54) for n, qid in enumerate(ids)}
    assert compare(base, candidate, ids)["gain"] == pytest.approx(54 / 114)
    with pytest.raises(ValueError, match="questions differ"):
        compare(base, candidate, ids + ["missing"])


def test_encoder_reused_across_build_and_queries(monkeypatch):
    loads = []
    calls = []

    def load(model, revision):
        loads.append((model, revision))
        return SimpleNamespace(name=model)

    monkeypatch.setattr(static, "Encoder", load)
    monkeypatch.setattr(static.Current, "build", lambda *args: calls.append(static.store.get_embedder()))
    monkeypatch.setattr(static.Current, "query", lambda *args: calls.append(static.semantic.get_embedder()))
    for model in ("first", "second"):
        adapter = static.StaticAdapter()
        adapter.model = model
        adapter.revision = "pinned"
        adapter.build(None, None)
        adapter.query("one")
        adapter.query("two")
        assert all(encoder is adapter.encoder for encoder in calls[-3:])
    assert loads == [("first", "pinned"), ("second", "pinned")]
    assert calls[0] is not calls[3]
