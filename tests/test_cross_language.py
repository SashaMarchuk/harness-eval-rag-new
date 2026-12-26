"""Trace benchmark evidence through the local index and the paired scores."""
from contextlib import closing
from pathlib import Path

from mnv.embeddings import HashEmbedder
from mnv.find import find, load_candidates, open_find_store
from mnv.ingest import read_transcript
from mnv.retrieval_eval import read_gold, score

BENCH = Path(__file__).parent / "eval" / "bench"


def test_cross_language_windows_and_scores(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(BENCH.parents[2] / "bench"))
    from candidates.embeddings.current import Adapter
    from run import evaluate

    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    meetings = BENCH / "meetings"
    rows = read_gold(BENCH / "retrieval-gold.jsonl")
    tagged = [row for row in rows if "cross-language" in row["tags"]]
    assert len(tagged) == 54
    faros = read_transcript(meetings / "faros.srt").utterances
    assert "muelle viejo" in faros[0].text
    assert "viento" in faros[1].text

    adapter = Adapter()
    adapter.build(meetings, tmp_path / "index")
    with closing(open_find_store(adapter.stores[0])) as conn:
        windows = load_candidates(conn, adapter.filters)
    for row in tagged:
        for span in row["relevant"]:
            assert any(
                window.meeting_id == span["meeting_id"]
                and first <= span["first"] <= span["last"] <= last
                for window, _ in windows.values()
                for first, last in [adapter.positions[window.item_type, window.item_id]]
            ), row["qid"]

    target = next(vector for window, vector in windows.values()
                  if window.meeting_id == "faros" and "muelle viejo" in window.text)
    questions = [row for row in tagged if row["qid"] in {"r-faros-1", "r-faros-2"}]
    assert [row["relevant"][0]["first"] for row in questions] == [1, 2]
    monkeypatch.setattr(HashEmbedder, "embed_query", lambda self, text: target)
    # Even a perfect vector match can lose to windows present in both lists.
    fused = find(adapter.stores, questions[0]["query"], adapter.filters, 50, role=adapter.role)
    match = next(hit for hit in fused if hit.meeting_id == "faros")
    assert not match.keyword_matched
    assert match.vector_score == max(hit.vector_score for hit in fused)
    assert fused.index(match) >= 10
    assert all(hit.keyword_matched for hit in fused[:10])

    # Isolate vector retrieval. A lexical match can outrank even a perfect vector.
    monkeypatch.setattr("mnv.find.bm25_scores", lambda conn, terms, filters: {})
    for row in questions:
        hits = adapter.query(row["query"])
        assert hits[0][0] == "faros"
        assert score(row["relevant"], hits, (5, 10))["mrr@10"] == 1

    # The runner must ignore a wrong meeting and a disjoint window.
    control = next(row for row in rows if row["qid"] == "r-harbor-west-1")
    hits = [("harbor-west", 1, 2), ("faros", 3, 4), ("faros", 1, 2)]
    monkeypatch.setattr(adapter, "build", lambda meetings, index: None)
    monkeypatch.setattr(adapter, "query", lambda text: hits)
    report = evaluate(adapter, meetings, tmp_path, [*questions, control], [])
    assert [row["metrics"]["mrr@10"] for row in report["rows"]] == [1 / 3, 1 / 3, 1]
    assert report["tags"]["cross-language"]["recall@5"] == 1
