"""Local adapters declare a literal PACKAGES = {import_name: distribution_name}.
Adapter.build(meetings, index) prepares the index. Adapter.query(text) returns
ranked (meeting_id, first, last) spans.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import resource
import shlex
import sys
import tempfile
from collections import defaultdict
from importlib.metadata import distribution
from pathlib import Path
from time import perf_counter

import numpy as np

from mnv.retrieval_eval import aggregate, read_gold, score

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "bench/candidates"
METRICS = ("recall@5", "recall@10", "mrr@10", "ndcg@10")


def load_adapter(args, parser):
    valid_area = args.area.isidentifier() or args.area == "lexical-fusion"
    if not valid_area or not args.candidate.isidentifier():
        parser.error("expected local adapter identifiers")
    path = CANDIDATES / args.area / (args.candidate + ".py")
    if path.resolve() != path or not path.is_file():
        parser.error("unknown candidate")
    tree = ast.parse(path.read_text())
    packages = next(
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "PACKAGES" for target in node.targets
        )
    )
    for name, package in packages.items():
        try:
            missing = importlib.util.find_spec(name) is None
        except ModuleNotFoundError as error:
            if not error.name or not name.startswith(error.name + "."):
                raise
            missing = True
        if missing:
            options = " ".join(f"--with {shlex.quote(pkg)}" for pkg in packages.values())
            command = shlex.join(["python", "bench/run.py", *sys.argv[1:]])
            parser.exit(2, f"Missing {package}. Use uv run {options} {command}\n")
    spec = importlib.util.spec_from_file_location("candidate", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.Adapter(), packages.values()


def installed_bytes(packages):
    files = {entry.locate().resolve() for name in packages
             for entry in distribution(name.partition("==")[0]).files or ()}
    return sum(path.stat().st_size for path in files if path.is_file())


def evaluate(adapter, meetings, index, gold, packages, *, fingerprint=False):
    scorer = getattr(adapter, "score", score)
    start = perf_counter()
    adapter.build(meetings, index)
    build = perf_counter() - start
    rows, times = [], []
    tags = defaultdict(list)
    for row in gold:
        start = perf_counter()
        hits = list(adapter.query(row["query"]))
        times.append((perf_counter() - start) * 1000)
        # Some libraries reject empty inputs or count unjudged rows as misses.
        row_scorer = scorer if row["relevant"] and hits else score
        scores = row_scorer(row["relevant"], hits, (5, 10))
        metrics = {key: scores[key] for key in METRICS}
        result = {"qid": row["qid"], "metrics": metrics}
        if fingerprint:
            inputs = json.dumps([row["relevant"], hits], sort_keys=True, separators=(",", ":"))
            result["fingerprint"] = hashlib.sha256(inputs.encode()).hexdigest()
        rows.append(result)
        for tag in set(row.get("tags", [])):
            tags[tag].append(metrics)
    overall, excluded = aggregate([row["metrics"] for row in rows])
    p50, p95 = np.percentile(times, [50, 95])
    costs = {
        "build_seconds": build,
        "query_p50_ms": p50,
        "query_p95_ms": p95,
        "index_bytes": sum(p.stat().st_size for p in index.rglob("*") if p.is_file()),
        "extra_bytes": installed_bytes(packages),
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if sys.platform == "darwin" else 1024),
    }
    return {"n": len(rows), "metrics": overall, "excluded": excluded, "rows": rows,
            "tags": {tag: aggregate(values)[0] for tag, values in tags.items()}, "costs": costs}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--area", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--set", type=Path, default=ROOT / "tests/eval")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    adapter, packages = load_adapter(args, parser)
    meetings = args.set / "meetings"
    if args.set.resolve() == ROOT / "tests/eval":
        meetings = ROOT / "data"
    gold = read_gold(args.set / "retrieval-gold.jsonl")
    if not gold:
        parser.error("empty benchmark set")
    with tempfile.TemporaryDirectory() as temp:
        report = evaluate(
            adapter, meetings, Path(temp) / "index", gold, packages,
            fingerprint=args.area == "metrics",
        )
    if args.json:
        print(json.dumps(report, sort_keys=True, allow_nan=False))
    else:
        print("overall", report["metrics"])
        for tag, metrics in sorted(report["tags"].items()):
            print(tag, metrics)
        for name, value in report["costs"].items():
            print(name, value)


if __name__ == "__main__":
    main()
