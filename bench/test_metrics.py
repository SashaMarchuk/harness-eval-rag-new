import run


def test_scoring_and_fingerprints(tmp_path):
    class Ranking:
        def build(self, meetings, index):
            index.mkdir()

        def query(self, text):
            hits = [("a", 1, 1), ("b", 1, 1)]
            return hits[::-1] if text == "reverse" else hits

    class Scorer(Ranking):
        def score(self, relevant, hits, cutoffs):
            assert cutoffs == (5, 10)
            return dict.fromkeys(run.METRICS, 0.25 if relevant else None)

    span = {"meeting_id": "a", "first": 1, "last": 1}
    gold = [
        {"qid": "1", "query": "first", "relevant": [span], "tags": ["all"]},
        {"qid": "2", "query": "reverse", "relevant": [span]},
        {"qid": "3", "query": "first", "relevant": [], "tags": ["all"]},
    ]
    current = run.evaluate(Ranking(), tmp_path, tmp_path / "base", gold, [], fingerprint=True)
    custom = run.evaluate(Scorer(), tmp_path, tmp_path / "custom", gold, [], fingerprint=True)
    assert current["metrics"]["mrr@10"] == 0.75
    assert custom["metrics"] == custom["tags"]["all"] == dict.fromkeys(run.METRICS, 0.25)
    assert custom["excluded"] == dict.fromkeys(run.METRICS, 1)
    fingerprints = [row["fingerprint"] for row in current["rows"]]
    assert len(set(fingerprints)) == 3
    assert fingerprints == [row["fingerprint"] for row in custom["rows"]]
    plain = run.evaluate(Ranking(), tmp_path, tmp_path / "plain", gold, [])
    assert "fingerprint" not in plain["rows"][0]
