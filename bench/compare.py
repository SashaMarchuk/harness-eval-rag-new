"""Compare two benchmark reports by question ID."""
import argparse
import json
import math
from pathlib import Path

import numpy as np


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("expected a finite number")
    return value


def questions(report):
    rows = {}
    for row in report["rows"]:
        qid = row["qid"]
        if not isinstance(qid, str) or not qid.strip() or qid in rows:
            raise ValueError("invalid or duplicate question ID")
        rows[qid] = row["metrics"]
    if not rows:
        raise ValueError("empty report")
    return rows


def bootstrap(differences):
    values = np.asarray(differences)
    rng = np.random.default_rng(0)
    samples = np.empty(10_000)
    batch = max(1, 1_000_000 // len(values))
    for start in range(0, len(samples), batch):
        target = samples[start:start + batch]
        indices = rng.integers(len(values), size=(len(target), len(values)))
        target[:] = values[indices].mean(axis=1)
    return values.mean(), *np.percentile(samples, [2.5, 97.5])


def compare(a, b):
    left, right = questions(a), questions(b)
    if left.keys() != right.keys():
        raise ValueError("question sets differ")
    metrics = a["metrics"].keys()
    if metrics != b["metrics"].keys() or a["costs"].keys() != b["costs"].keys():
        raise ValueError("measurement names differ")
    lines = []
    for name in sorted(metrics):
        differences = []
        for qid in sorted(left):
            x, y = left[qid][name], right[qid][name]
            if x is None and y is None:
                continue
            differences.append(number(y) - number(x))
        if differences:
            gain, low, high = bootstrap(differences)
            lines.append(f"{name} {gain:+.6f} (95% CI [{low:+.6f}, {high:+.6f}])")
        else:
            lines.append(f"{name} undefined")
    for name in sorted(a["costs"]):
        x, y = number(a["costs"][name]), number(b["costs"][name])
        change = f"{(y - x) / x:+.2%}" if x else "undefined"
        lines.append(f"{name} {change}")
    return "\n".join(lines)


def ranking(held):
    if held.keys() != {"BEN-001", "QMSum", "QMSum train"}:
        raise ValueError("Missing dataset")
    lines = []
    passed = True
    for name, rows in held.items():
        ids = [row["qid"] for row in rows]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("Empty or duplicate pairs")
        tags = sorted({tag for row in rows for tag in row.get("tags", [])})
        if name == "BEN-001" and not {"speaker", "time"}.issubset(tags):
            raise ValueError("Missing tags")
        for tag in [None, *tags]:
            subset = [row for row in rows if tag is None or tag in row.get("tags", [])]
            differences = [number(row["convex"]) - number(row["rrf"]) for row in subset]
            gain, low, high = bootstrap(differences)
            label = f"{name} {tag or 'overall'}"
            before = np.mean([row["rrf"] for row in subset])
            after = np.mean([row["convex"] for row in subset])
            lines.append(
                f"| {label} | {len(subset)} | {before:.6f} | {after:.6f} | "
                f"{gain:+.6f} | [{low:+.6f}, {high:+.6f}] |"
            )
            if name in ("QMSum", "QMSum train") and tag is None:
                passed &= low > 0
            if name == "BEN-001" and tag in (None, "speaker", "time"):
                passed &= low > -0.02
    return bool(passed), lines


def default_fusion(passed):
    return "convex" if passed else "rrf"


def refresh_modes(previous, current, record):
    if previous != current:
        record()


def ranking_report(directory):
    from tune_fusion import datasets, tune

    report, held = tune(datasets(directory, "model2vec"))
    return finish_ranking(directory, report, held)


def finish_ranking(directory, report, held):
    from tune_fusion import AUDIT, independent_check

    from mnv.embeddings import Model2VecEmbedder

    configured = json.loads(AUDIT.read_text())["default_weight"]
    if configured != report["default_weight"]:
        raise ValueError("Tuning audit mismatch")
    held["QMSum train"] = independent_check(directory, configured)
    passed, lines = ranking(held)
    default = default_fusion(passed)
    decision = "passed" if passed else "failed"
    weights = [fold["weight"] for fold in report["folds"]]
    reference = np.mean([row["rrf"] for row in held["QMSum"]])
    return "\n".join([
        "# Ranking quality gate", "",
        f"RNK-002 {decision}. Default fusion is `{default}`. Keyword weight is {configured}.",
        "",
        f"Cached model `{Model2VecEmbedder.name}`. Five paired meeting folds, seed 0.",
        f"Training winners by fold were {weights}. Each winner scored its held-out pair.",
        "Recall@5 gains compare guarded convex fusion with RRF. The paired bootstrap",
        "used 10,000 question resamples with seed 0. The gate used unrounded bounds.",
        "",
        "All 70 QMSum validation and test meetings shared one store in every fold.",
        "Only the questions were split. Every query searched the full corpus.",
        "The independent training split used one store for 162 meetings and 1,095 questions.",
        "Only the selected weight was checked there, after tuning.",
        "",
        "After the first gate failed, we changed the tuning rule and normalisation.",
        "The first run maximised mean recall and scaled missing scores as zero.",
        "At weight 0.2, the QMSum change was -0.023909 [-0.041580, -0.006237].",
        "BEN-001 gained +0.104167 [+0.066667, +0.145833].",
        "We now maximise the smaller gain and assign missing scores zero after scaling.",
        f"QMSum RRF recall@5 was {reference:.6f}, a difference of {reference - 0.311:+.6f} from D2 (0.311).",
        "",
        "| Set and tag | Questions | RRF recall@5 | Convex recall@5 | Gain | 95% interval |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
        *lines,
    ])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("a", type=Path, nargs="?")
    parser.add_argument("b", type=Path, nargs="?")
    parser.add_argument("--ranking", action="store_true")
    parser.add_argument("--qmsum", type=Path)
    args = parser.parse_args()
    if args.ranking:
        if not args.qmsum or args.a or args.b:
            parser.error("Use --ranking --qmsum DIR")
        print(ranking_report(args.qmsum))
        return
    if not args.a or not args.b or args.qmsum:
        parser.error("Supply two reports")
    try:
        print(compare(json.loads(args.a.read_text()), json.loads(args.b.read_text())))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
