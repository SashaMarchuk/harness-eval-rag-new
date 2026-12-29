"""Tune fusion on paired, meeting-disjoint folds of two retrieval sets."""
import argparse
import hashlib
import json
import os
import random
import tempfile
from collections import Counter
from contextlib import closing
from fractions import Fraction
from pathlib import Path

import qmsum

from mnv.config import SearchSettings
from mnv.find import Filters, combine, open_find_store, rank_candidates, store_ref
from mnv.retrieval_eval import _positions, read_gold, score
from mnv.store import ingest

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "tests/eval/bench"
AUDIT = ROOT / "docs/audit/fusion-tuning.json"
GRID = tuple(i / 10 for i in range(11))


def folds(rows):
    groups = {}
    for row in rows:
        names = {span["meeting_id"] for span in row["relevant"]}
        merged = names.union(*(groups.get(name, set()) for name in names))
        for name in merged:
            groups[name] = merged
    meetings = sorted({tuple(sorted(group)) for group in groups.values()})
    random.Random(0).shuffle(meetings)
    assignment = {name: i % 5 for i, group in enumerate(meetings) for name in group}
    return [assignment[row["relevant"][0]["meeting_id"]] for row in rows]


def evaluate(source, index, rows, embedder, weights=GRID):
    ingest(source, index, embedder)
    store = store_ref(index)
    filters = Filters()
    with closing(open_find_store(store)) as conn:
        positions = _positions(conn, filters.types)
    for row in rows:
        ranked, _ = rank_candidates(
            [store], row["query"], filters, role=None, config=None, detect_language=True
        )
        recalls = {}
        for weight in (*weights, "rrf"):
            settings = SearchSettings("rrf") if weight == "rrf" else SearchSettings("convex", weight)
            hits = combine(ranked, settings, 5)
            spans = [(hit.meeting_id, *positions[hit.item_type, hit.item_id]) for hit in hits]
            recalls[weight] = score(row["relevant"], spans, (5,))["recall@5"]
        yield {**row, "recalls": recalls}


def datasets(directory, embedder):
    if embedder == "model2vec" and os.getenv("HF_HUB_OFFLINE") != "1":
        raise SystemExit("Set HF_HUB_OFFLINE=1 to use cached model weights")
    files = {split: (directory / f"{split}.jsonl").read_bytes() for split in ("val", "test")}
    for split, raw in files.items():
        if hashlib.sha256(raw).hexdigest() != qmsum.FILES[split]:
            raise ValueError(f"Invalid {split} digest")
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        root = Path(tmp)
        meetings = qmsum.convert(root, files)
        synthetic = list(evaluate(
            BENCH / "meetings", root / "synthetic", read_gold(BENCH / "retrieval-gold.jsonl"), embedder
        ))
        queries = [row for rows in meetings.values() for row in rows]
        real = list(evaluate(root / "data", root / "qmsum", queries, embedder))
        return {"BEN-001": synthetic, "QMSum": real}


def independent_check(directory, weight):
    raw = (directory / "train.jsonl").read_bytes()
    if hashlib.sha256(raw).hexdigest() != qmsum.FILES["train"]:
        raise ValueError("Invalid train digest")
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        root = Path(tmp)
        meetings = qmsum.convert(root, {"train": raw})
        queries = [row for rows in meetings.values() for row in rows]
        results = evaluate(root / "data", root / "index", queries, "model2vec", (weight,))
        return [
            {"qid": row["qid"], "convex": row["recalls"][weight], "rrf": row["recalls"]["rrf"]}
            for row in results
        ]


def mean(rows, weight):
    return sum(row["recalls"][weight] for row in rows) / len(rows)


def exact_recall(row, weight):
    # Recall is the fraction of relevant spans credited by score().
    total = len(row["relevant"])
    return Fraction(round(row["recalls"][weight] * total), total)


def objective(sets, weight):
    gains = [
        sum(exact_recall(row, weight) - exact_recall(row, "rrf") for row in rows) / len(rows)
        for rows in sets.values()
    ]
    return min(gains), sum(gains) / len(gains)


def default_weight(results):
    counts = Counter(result["weight"] for result in results)
    return max(counts, key=lambda w: (counts[w], w))


def tune(sets):
    assignments = {name: folds(rows) for name, rows in sets.items()}
    results = []
    held_out = {}
    for fold in range(5):
        train = {}
        test = {}
        for name, rows in sets.items():
            pairs = list(zip(rows, assignments[name], strict=True))
            train[name] = [row for row, part in pairs if part != fold]
            test[name] = [row for row, part in pairs if part == fold]
        winner = max(GRID, key=lambda w: (objective(train, w), w))
        results.append({
            "fold": fold, "weight": winner,
            "held_out_recall@5": {name: mean(rows, winner) for name, rows in test.items()},
        })
        for name, rows in test.items():
            held_out.setdefault(name, []).extend(
                {**row, "convex": row["recalls"][winner], "rrf": row["recalls"]["rrf"]}
                for row in rows
            )
    report = {
        "folds": results,
        "mean_recall@5": {
            name: {str(w): mean(rows, w) for w in GRID} for name, rows in sets.items()
        },
        "default_weight": default_weight(results),
    }
    return report, held_out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--qmsum", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=AUDIT)
    args = parser.parse_args()
    embedder = os.getenv("MNV_EMBEDDER", "model2vec")
    if embedder not in ("hash", "model2vec"):
        parser.error("Select a local embedder")
    if embedder == "hash" and args.output.resolve() == AUDIT:
        parser.error("Use --output for hash tuning")
    report, _ = tune(datasets(args.qmsum, embedder))
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
