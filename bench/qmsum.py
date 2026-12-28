"""Evaluate QMSum specific queries without retaining public transcripts or questions."""

import argparse
import hashlib
import io
import json
import os
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen

from mnv.cli import main as mnv
from mnv.embeddings import Model2VecEmbedder
from mnv.retrieval_eval import aggregate
from mnv.retrieval_eval import score as retrieval_score

COMMIT = "83d7768c1f2b4dfeb091385d3dc7e239b8e5bb7e"
AUDIT = Path(__file__).resolve().parents[1] / "docs/audit/qmsum.json"
FILES = {
    "train": "55964a968e4b4c1c9da2434678f213f3b70c0c3d3cf609f5cd4ecd44cc8d2427",
    "val": "fc7444e241bdbe6997c01720d07f1a58b7357284acb73f909766e5a4700db49f",
    "test": "6bcd428211260ad2efae3af76cbaf6a7f5ae4bb5e1e59c45a4b8e89539cb9208",
}
CREDITS = (
    "QMSum by Yale-LILY (MIT) https://github.com/Yale-LILY/QMSum\n"
    "AMI Meeting Corpus https://groups.inf.ed.ac.uk/ami/corpus/\n"
    "ICSI Meeting Corpus https://groups.inf.ed.ac.uk/ami/icsi/\n"
    "AMI and ICSI (CC BY 4.0) https://creativecommons.org/licenses/by/4.0/"
)


def download(split):
    url = f"https://raw.githubusercontent.com/Yale-LILY/QMSum/{COMMIT}/data/ALL/jsonl/{split}.jsonl"
    with urlopen(url, timeout=120) as response:
        return response.read()


def convert(root, files):
    data = root / "data"
    data.mkdir()
    meetings = {}
    for split, raw in files.items():
        for number, line in enumerate(raw.splitlines(), 1):
            meeting = json.loads(line)
            name = f"{split}-{number}"
            # Untimed segments avoid merging. Keep blank turns so positions stay aligned.
            segments = [
                {"speaker": turn["speaker"], "text": turn["content"].strip() or "[empty]"}
                for turn in meeting["meeting_transcripts"]
            ]
            path = data / f"{name}.json"
            path.write_text(json.dumps({"segments": segments}))
            rows = []
            for i, query in enumerate(meeting["specific_query_list"], 1):
                ranges = []
                for start, end in query["relevant_text_span"]:
                    # Keep the published positions required by QLT-003. Position zero
                    # refers to the first utterance in the one-based store.
                    first, last = max(1, int(start)), max(1, int(end))
                    if not 1 <= first <= last <= len(segments):
                        raise ValueError(f"Invalid span in {name}")
                    ranges.append({"meeting_id": name, "first": first, "last": last})
                rows.append({"qid": f"{name}-{i}", "query": query["query"], "relevant": ranges})
            meetings[path] = rows
    return meetings


def run(root, *args):
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(root),
        "HF_HOME": os.environ.get("HF_HOME", str(Path.home() / ".cache/huggingface")),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "PYTHONUTF8": "1",
    }
    if "HF_HUB_CACHE" in os.environ:
        env["HF_HUB_CACHE"] = os.environ["HF_HUB_CACHE"]
    output = io.StringIO()
    with patch.dict(os.environ, env, clear=True), redirect_stdout(output):
        if mnv(["--config", str(root / "mnv.yaml"), *map(str, args)]):
            raise ValueError("Benchmark command failed")
    return output.getvalue()


def evaluate(root, store, gold):
    return json.loads(
        run(root, "eval", "retrieval", "--store", store, "--gold", gold, "--json")
    )


def score(root, source, rows, embedder):
    with tempfile.TemporaryDirectory(dir=root) as directory:
        store = Path(directory) / "index"
        gold = Path(directory) / "gold.jsonl"
        gold.write_text("".join(json.dumps(row) + "\n" for row in rows))
        run(root, "ingest", source, "--store", store, "--embedder", embedder)
        report = evaluate(root, store, gold)
        if any(report["excluded"].values()) or [row["qid"] for row in report["rows"]] != [
            row["qid"] for row in rows
        ]:
            raise ValueError("Incomplete retrieval report")
        return report["rows"]


def summarize(rows):
    expected = retrieval_score([], [], (5, 10)).keys()
    if any(row["metrics"].keys() != expected for row in rows):
        raise ValueError("Incomplete retrieval metrics")
    metrics, excluded = aggregate([row["metrics"] for row in rows])
    if (
        not rows
        or any(excluded.values())
        or any(not 0 <= value <= 1 for value in metrics.values())
    ):
        raise ValueError("Incomplete retrieval metrics")
    return {"queries": len(rows), **metrics}


def results(rows):
    return {
        "overall": summarize(rows),
        **{
            split: summarize([row for row in rows if row["qid"].startswith(split + "-")])
            for split in FILES
        },
    }


def benchmark(root, files, embedder):
    (root / "mnv.yaml").write_text(f"models: {{embed: {{type: {embedder}}}}}\n")
    meetings = convert(root, files)
    queries = [row for rows in meetings.values() for row in rows]
    corpus = score(root, root / "data", queries, embedder)
    meeting = []
    for source, rows in meetings.items():
        meeting.extend(score(root, source, rows, embedder))
    return {
        "commit": COMMIT,
        "embedder": Model2VecEmbedder.name if embedder == "model2vec" else "hash",
        "date": datetime.now(UTC).isoformat(),
        "meetings": len(meetings),
        "corpus": results(corpus),
        "meeting": results(meeting),
    }


def check(report, baseline):
    for scope in ("corpus", "meeting"):
        try:
            before = baseline["hash"][scope]["overall"]["recall@10"]
            after = report[scope]["overall"]["recall@10"]
            if any(type(v) not in (int, float) or not 0 <= v <= 1 for v in (before, after)):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            print(f"Invalid recall@10 for {scope}", file=sys.stderr)
            return 1
        if Decimal(str(before)) - Decimal(str(after)) > Decimal("0.02"):
            print(f"{scope} recall@10 dropped from {before} to {after}", file=sys.stderr)
            return 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--embedder", choices=("hash", "model2vec"), default="hash")
    parser.add_argument("--check", type=Path)
    args = parser.parse_args(argv)
    if args.check and args.embedder != "hash":
        parser.error("--check requires the hash embedder")
    if args.out:
        output = args.out / "qmsum.json"
        for baseline in (AUDIT, args.check):
            if (
                baseline is not None
                and baseline.exists()
                and output.exists()
                and output.samefile(baseline)
            ):
                parser.error("--out cannot overwrite the baseline")
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=3) as pool:
        files = dict(zip(FILES, pool.map(download, FILES), strict=True))
    for split, raw in files.items():
        if hashlib.sha256(raw).hexdigest() != FILES[split]:
            print(f"Checksum mismatch: {split}.jsonl", file=sys.stderr)
            return 2
    with tempfile.TemporaryDirectory() as directory:
        report = benchmark(Path(directory), files, args.embedder)
    report["elapsed_seconds"] = time.monotonic() - start
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "qmsum.json").write_text(json.dumps(report, indent=2) + "\n")
    print(CREDITS)
    print(json.dumps(report))
    if args.check:
        return check(report, json.loads(args.check.read_text()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
