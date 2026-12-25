"""Match stored extraction items to gold utterance ranges."""

from collections import Counter
from contextlib import closing
from fractions import Fraction

from mnv.find import open_find_store
from mnv.retrieval_eval import _nonempty, valid_range
from mnv.summary_eval import meeting_store


def valid_row(row):
    if not isinstance(row, dict) or not _nonempty(row.get("meeting_id")):
        return False
    items = row.get("items")
    return isinstance(items, list) and all(
        isinstance(item, dict)
        and item.get("type") in ("decision", "commitment", "quote")
        and valid_range({**item, "meeting_id": row["meeting_id"]})
        for item in items
    )


def _overlap(a, b):
    first = max(a["first"], b["first"])
    last = min(a["last"], b["last"])
    intersection = max(0, last - first + 1)
    union = a["last"] - a["first"] + b["last"] - b["first"] + 2 - intersection
    return Fraction(intersection, union)


def match_counts(gold, predicted):
    pairs = []
    for i, expected in enumerate(gold):
        for j, actual in enumerate(predicted):
            if expected["type"] == actual["type"]:
                overlap = _overlap(expected, actual)
                if overlap >= Fraction(1, 2):
                    pairs.append((overlap, i, j))

    used_gold, used_predictions = set(), set()
    matches = Counter()
    for _, i, j in sorted(pairs, key=lambda pair: -pair[0]):
        if i not in used_gold and j not in used_predictions:
            used_gold.add(i)
            used_predictions.add(j)
            matches[gold[i]["type"]] += 1
    return matches


def _metrics(kind, matches, expected, predicted):
    return {
        f"{kind}_precision": matches / predicted if predicted else 0,
        f"{kind}_recall": matches / expected if expected else 0,
        f"{kind}_f1": 2 * matches / (expected + predicted) if expected + predicted else 0,
    }


def score_row(row, config, stores, positions):
    meeting_id = row["meeting_id"]
    with closing(open_find_store(meeting_store(stores, meeting_id))) as conn:
        predictions = []
        if conn.execute(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_schema='main' AND table_name='items'"
        ).fetchone():
            predictions = [
                {"type": kind, "first": first, "last": last}
                for kind, first, last in conn.execute(
                    "SELECT type, first_utterance, last_utterance FROM items "
                    "WHERE meeting_id = ? ORDER BY item_id", [meeting_id],
                ).fetchall()
            ]

    gold = row["items"]
    matches = match_counts(gold, predictions)
    expected = Counter(item["type"] for item in gold)
    predicted = Counter(item["type"] for item in predictions)
    metrics = _metrics("micro", sum(matches.values()), len(gold), len(predictions))
    for kind in sorted(expected.keys() | predicted.keys()):
        metrics.update(_metrics(kind, matches[kind], expected[kind], predicted[kind]))
    return metrics


def calls(gold, config, stores):
    return {}
