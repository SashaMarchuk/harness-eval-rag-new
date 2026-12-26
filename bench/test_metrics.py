import run
from candidates.metrics.projection import project


def test_installed_bytes_accepts_pinned_names():
    assert run.installed_bytes(["numpy==1"]) == run.installed_bytes(["numpy"]) > 0


def test_projection_credits_first_overlap_and_keeps_misses():
    gold = [
        {"meeting_id": "a", "first": 2, "last": 3},
        {"meeting_id": "a", "first": 3, "last": 4, "grade": 2},
        {"meeting_id": "b", "first": 3, "last": 4},
    ]
    judgments, ranking = project(gold, [("a", 1, 3), ("a", 3, 4)])
    assert judgments == {"q": {"1": 2, "missing-2": 1}}
    assert ranking == {"q": {"1": -1.0, "2": -2.0}}


def test_scoring_and_fingerprints(tmp_path):
    class Ranking:
        def build(self, meetings, index):
            index.mkdir()

        def query(self, text):
            if text == "miss":
                return []
            hits = [("a", 1, 1), ("b", 1, 1)]
            return hits[::-1] if text == "reverse" else hits

    class Scorer(Ranking):
        def score(self, relevant, hits, cutoffs):
            assert cutoffs == (5, 10)
            assert relevant and hits
            return dict.fromkeys(run.METRICS, 0.25)

    span = {"meeting_id": "a", "first": 1, "last": 1}
    gold = [
        {"qid": "1", "query": "first", "relevant": [span], "tags": ["all"]},
        {"qid": "2", "query": "reverse", "relevant": [span]},
        {"qid": "3", "query": "first", "relevant": [], "tags": ["all"]},
        {"qid": "4", "query": "miss", "relevant": [span]},
    ]
    current = run.evaluate(Ranking(), tmp_path, tmp_path / "base", gold, [], fingerprint=True)
    custom = run.evaluate(Scorer(), tmp_path, tmp_path / "custom", gold, [], fingerprint=True)
    assert current["metrics"]["mrr@10"] == 0.5
    assert custom["metrics"] == dict.fromkeys(run.METRICS, 0.5 / 3)
    assert custom["tags"]["all"] == dict.fromkeys(run.METRICS, 0.25)
    assert custom["rows"][2]["metrics"] == dict.fromkeys(run.METRICS)
    assert custom["rows"][3]["metrics"] == dict.fromkeys(run.METRICS, 0.0)
    assert custom["excluded"] == dict.fromkeys(run.METRICS, 1)
    fingerprints = [row["fingerprint"] for row in current["rows"]]
    assert len(set(fingerprints)) == 4
    assert fingerprints == [row["fingerprint"] for row in custom["rows"]]
    plain = run.evaluate(Ranking(), tmp_path, tmp_path / "plain", gold, [])
    assert "fingerprint" not in plain["rows"][0]
