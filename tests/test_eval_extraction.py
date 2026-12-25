"""Offline extraction evaluation checks."""

from fractions import Fraction

import duckdb
import pytest

from mnv import extraction_eval
from mnv.embeddings import HashEmbedder
from mnv.find import UNBUILT_TYPES, store_ref
from mnv.retrieval_eval import aggregate
from mnv.store import STORE_FILE, create_store_schema


def item(first, last, kind="commitment"):
    return {"type": kind, "first": first, "last": last}


def test_overlap_too_small():
    expected, actual = item(3, 6), item(5, 8)
    assert extraction_eval._overlap(expected, actual) == Fraction(2, 6)
    assert extraction_eval.match_counts([expected], [actual]) == {}


@pytest.mark.parametrize(("gold", "predicted", "count"), [
    ([item(1, 2)], [item(2, 2)], 1),
    ([item(1, 2)], [item(3, 4)], 0),
    ([item(1, 2)], [item(1, 2, "quote")], 0),
    ([item(1, 2)] * 2, [item(1, 2)], 1),
    ([item(1, 2)], [item(1, 2)] * 2, 1),
    ([item(1, 2), item(1, 1)], [item(1, 1), item(2, 2)], 2),
    ([item(1, 2), item(1, 1)], [item(1, 2), item(2, 2)], 1),
    ([item(1, 10**30)], [item(1, 10**30 // 2)], 1),
])
def test_competing_ranges(gold, predicted, count):
    assert extraction_eval.match_counts(gold, predicted)["commitment"] == count


@pytest.mark.parametrize("bad", [
    None, {}, item(0, 1), item(-1, 2), item(True, 1), item(1, 1.5),
    item(2, 1), item(1, 2, "other"), item(1, 2, []),
])
def test_invalid_item(bad):
    assert not extraction_eval.valid_row({"meeting_id": "launch", "items": [bad]})


@pytest.fixture
def store(tmp_path):
    with duckdb.connect(str(tmp_path / STORE_FILE)) as conn:
        create_store_schema(conn, HashEmbedder, None)
        for name in ("launch", "other"):
            conn.execute(
                "INSERT INTO meetings VALUES (?, ?, NULL, [], NULL, '', [], [], "
                "'source', 'digest', NULL, ?)", [name, name, [0] * HashEmbedder.dimension],
            )
    return store_ref(tmp_path)


def score(store, meeting, items):
    row = {"meeting_id": meeting, "items": items}
    assert extraction_eval.valid_row(row)
    return extraction_eval.score_row(row, None, [store], {})


def zero_metrics(*kinds):
    return {f"{kind}_{metric}": 0 for kind in kinds for metric in ("precision", "recall", "f1")}


def test_empty_inputs(store):
    assert score(store, "launch", []) == {
        **zero_metrics(*UNBUILT_TYPES),
        "micro_precision": 0, "micro_recall": 0, "micro_f1": 0,
    }
    missing = score(store, "launch", [item(1, 1)])
    assert missing["commitment_precision"] == missing["commitment_recall"] == 0
    assert missing["commitment_f1"] == 0
    assert extraction_eval.calls([], None, [store]) == {}


def test_store_scores_and_aggregation(store):
    with duckdb.connect(str(store.store_dir / STORE_FILE)) as conn:
        conn.execute(
            "CREATE TABLE items(item_id VARCHAR, meeting_id VARCHAR, type VARCHAR, "
            "first_utterance INTEGER, last_utterance INTEGER)"
        )
        conn.execute(
            "INSERT INTO items VALUES ('a', 'launch', 'commitment', 5, 8), "
            "('b', 'launch', 'decision', 1, 2), ('c', 'launch', 'decision', 3, 4), "
            "('d', 'launch', 'decision', 4, 5), ('e', 'other', 'quote', 1, 1)"
        )
    first = score(store, "launch", [item(3, 6), item(1, 2, "decision"), item(3, 4, "decision")])
    assert first == {
        **zero_metrics("quote"),
        "commitment_precision": 0, "commitment_recall": 0, "commitment_f1": 0,
        "decision_precision": 2 / 3, "decision_recall": 1, "decision_f1": 4 / 5,
        "micro_precision": 2 / 4, "micro_recall": 2 / 3, "micro_f1": 4 / 7,
    }
    second = score(store, "other", [])
    assert second["quote_precision"] == second["quote_recall"] == second["quote_f1"] == 0
    metrics, excluded = aggregate([first, second])
    assert metrics["quote_f1"] == 0 and excluded["quote_f1"] == 0
    assert metrics["micro_f1"] == 2 / 7 and excluded["micro_f1"] == 0


def test_compare_different_predictions_with_empty_meeting(store):
    with duckdb.connect(str(store.store_dir / STORE_FILE)) as conn:
        conn.execute(
            "CREATE TABLE items AS SELECT 'a' AS item_id, 'launch' AS meeting_id, "
            "'quote' AS type, 1 AS first_utterance, 1 AS last_utterance"
        )
    gold = [item(1, 1, "quote")]

    def report():
        return aggregate([score(store, "launch", gold), score(store, "other", [])])

    matched, excluded = report()
    with duckdb.connect(str(store.store_dir / STORE_FILE)) as conn:
        conn.execute("UPDATE items SET type = 'decision'")
    different, other_excluded = report()

    assert matched.keys() == different.keys() == excluded.keys() == other_excluded.keys()
    assert excluded == other_excluded and not any(excluded.values())
    for metric in ("precision", "recall", "f1"):
        assert matched[f"quote_{metric}"] == 0.5
        assert different[f"quote_{metric}"] == 0
        assert matched[f"decision_{metric}"] == different[f"decision_{metric}"] == 0
