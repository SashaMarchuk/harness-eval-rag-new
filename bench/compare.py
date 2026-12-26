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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("a", type=Path)
    parser.add_argument("b", type=Path)
    args = parser.parse_args()
    try:
        print(compare(json.loads(args.a.read_text()), json.loads(args.b.read_text())))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
