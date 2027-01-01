"""Measure the real mnv commands on a fresh synthetic corpus."""

import argparse
import json
import math
import os
import platform
import re
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from datetime import UTC, datetime
from importlib.metadata import distributions
from pathlib import Path

from generate import generate

# Frozen work that stands for the speed of the machine. The same `mnv find` takes up to 40 % longer
# on one hosted runner than on another, but its ratio to these imports stays within about 4 %.
# A change of this list needs a new docs/audit/scale-find.json.
REFERENCE = (
    "import asyncio, email.message, http.client, http.server, urllib.request, json, "
    "logging.config, dataclasses, inspect, typing, sqlite3, ssl, decimal, fractions, "
    "xml.etree.ElementTree, zipfile, tarfile, unittest.mock, multiprocessing.pool, "
    "concurrent.futures, argparse, ctypes, datetime, statistics, uuid, pydoc, doctest"
)


def configure(root: Path) -> None:
    config = "models:\n  embed: {type: hash}\nlanguage: {mode: multilingual}\n"
    (root / "mnv.yaml").write_text(config, encoding="utf-8")


def run(root: Path, *args: str) -> str:
    return execute(root, Path(sys.executable).with_name("mnv"), *args)


def execute(root: Path, *command: str | Path) -> str:
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(root),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "PYTHONUTF8": "1",
    }
    result = subprocess.run(
        command,
        cwd=root, env=env, capture_output=True, text=True, check=True,
    )
    return result.stdout


def ingest(root: Path, files: list[Path]) -> set[str]:
    output = run(root, "ingest", "data", "--store", "index", "--embedder", "hash")
    statuses = {}
    for line in output.splitlines():
        if line.startswith("saved: "):
            continue
        name, status = line.split(": ", 1)
        if name in statuses or not re.fullmatch(
            r"unchanged|\d+ utterances, \d+ windows, \d+ segments", status
        ):
            raise ValueError(f"Unexpected ingest output: {line}")
        statuses[name] = status
    if statuses.keys() != {path.stem for path in files}:
        raise ValueError("Ingest did not report every meeting exactly once")
    return {name for name, status in statuses.items() if status != "unchanged"}


def incremental(root: Path, files: list[Path]) -> dict:
    edited = files[:10]
    for path in edited:
        path.write_bytes(path.read_bytes().replace(b"Project", b"Revision", 1))
    processed = ingest(root, files)
    if processed != {path.stem for path in edited}:
        raise ValueError("Re-ingest did not process exactly the edited meetings")
    return {"processed": len(processed), "unchanged": len(files) - len(processed)}


def seconds(command: Callable[..., str], *args: str | Path) -> float:
    start = time.perf_counter()
    command(*args)
    return time.perf_counter() - start


def latencies(root: Path) -> tuple[list[float], list[float]]:
    """Time 100 finds, with the reference after every second one so both see the same machine."""
    finds, references = [], []
    for number in range(1, 101):
        finds.append(seconds(run, root, "find", f"Project{number:05d}", "--store", "index"))
        if number % 2 == 0:
            references.append(seconds(execute, root, sys.executable, "-c", REFERENCE))
    return finds, references


def require_text(record: dict, *fields: str) -> None:
    for field in fields:
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise ValueError(f"Invalid {field}")


def require_seconds(record: dict, *fields: str) -> None:
    for field in fields:
        value = record.get(field)
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"Invalid {field}")


def find_ratios(record: dict) -> dict[str, float]:
    """Find latency in units of the reference, which removes the speed of the machine."""
    require_seconds(record, "find_p50_seconds", "find_p95_seconds", "reference_p50_seconds")
    reference = record["reference_p50_seconds"]
    return {name: record[f"{name}_seconds"] / reference for name in ("find_p50", "find_p95")}


def find_limits(path: Path, python: str) -> dict[str, float]:
    runs = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(runs, list) or len(runs) != 10:
        raise ValueError("Expected ten recorded find runs")
    for run in runs:
        require_text(run, "run_id", "commit", "cpu", "python", "image_version")
        require_seconds(run, "ingest_seconds")
        if run["python"].split(".")[:2] != python.split(".")[:2]:
            raise ValueError(
                f"Python {python} differs from {run['python']} in the find baseline: "
                "record the baseline again"
            )
    ratios = [find_ratios(run) for run in runs]
    return {
        name: statistics.median(ratio[name] for ratio in ratios) * multiplier
        for name, multiplier in (("find_p50", 1.1), ("find_p95", 1.5))
    }


def metadata() -> dict:
    cpu = platform.processor()
    if sys.platform == "linux":
        cpu = next(
            line.partition(":")[2].strip()
            for line in Path("/proc/cpuinfo").read_text().splitlines()
            if line.startswith("model name")
        )
    return {
        "date": datetime.now(UTC).isoformat(),
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "run_id": os.getenv("GITHUB_RUN_ID", "local"),
        "runner": os.getenv("SCALE_RUNNER", "local"),
        "image": os.getenv("ImageOS", platform.system()),
        "image_version": os.getenv("ImageVersion", platform.release()),
        "architecture": platform.machine(),
        "cpu": cpu,
        "logical_cpus": os.cpu_count(),
        "python": platform.python_version(),
        "uv": subprocess.check_output(["uv", "--version"], text=True).strip(),
        "dependencies": {d.name: d.version for d in distributions()},
    }


def validate(record: dict) -> None:
    require_text(
        record, "date", "commit", "run_id", "runner", "image", "image_version",
        "architecture", "cpu", "python", "uv",
    )
    datetime.fromisoformat(record["date"])
    if not re.fullmatch("[0-9a-f]{40}", record["commit"]):
        raise ValueError("Invalid commit")
    if not isinstance(record.get("dependencies"), dict) or not record["dependencies"]:
        raise ValueError("Missing dependency versions")
    for field in ("peak_rss_bytes", "store_bytes", "meetings", "logical_cpus"):
        if type(record.get(field)) is not int or record[field] <= 0:
            raise ValueError(f"Invalid {field}")
    require_seconds(record, "ingest_seconds", "find_p50_seconds", "find_p95_seconds")
    if record["find_p50_seconds"] > record["find_p95_seconds"]:
        raise ValueError("Invalid latency order")
    if type(record.get("query_count")) is not int or record["query_count"] != 100 or type(record.get("seed")) is not int:
        raise ValueError("Invalid workload")
    if record.get("embedder") != "hash" or record.get("language_mode") != "multilingual":
        raise ValueError("Invalid store configuration")
    if record["meetings"] == 1000 and record.get("incremental") != {
        "processed": 10, "unchanged": 990
    }:
        raise ValueError("Invalid incremental counts")


def measure(meetings: int, seed: int) -> dict:
    record = metadata()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        configure(root)
        files = generate(root / "data", meetings, seed)
        start = time.perf_counter()
        processed = ingest(root, files)
        elapsed = time.perf_counter() - start
        if len(processed) != meetings:
            raise ValueError("Incomplete initial ingest")
        store_bytes = sum(p.stat().st_size for p in (root / "index").rglob("*") if p.is_file())
        timings, references = latencies(root)
        if meetings == 1000:
            record["incremental"] = incremental(root, files)
        peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        record.update(
            meetings=meetings, seed=seed, embedder="hash", language_mode="multilingual",
            query_count=len(timings), ingest_seconds=elapsed, store_bytes=store_bytes,
            find_p50_seconds=statistics.median(timings),
            find_p95_seconds=sorted(timings)[math.ceil(len(timings) * 0.95) - 1],
            reference_p50_seconds=statistics.median(references),
            peak_rss_bytes=peak * 1024 if sys.platform == "linux" else peak,
        )
    validate(record)
    return record


def check(baseline: Path, find_baseline: Path, current: Path) -> None:
    records = json.loads(baseline.read_text(encoding="utf-8"))
    if not isinstance(records, list) or len(records) != 2:
        raise ValueError("Expected two audit records")
    for record in records:
        validate(record)
    by_size = {record["meetings"]: record for record in records}
    if by_size.keys() != {1000, 10000}:
        raise ValueError("Expected 1,000 and 10,000 meeting records")
    reference = by_size[1000]
    measured = json.loads(current.read_text(encoding="utf-8"))
    validate(measured)
    for field in ("runner", "architecture", "meetings", "seed", "query_count",
                  "embedder", "language_mode"):
        if measured[field] != reference[field]:
            raise ValueError(f"Baseline mismatch: {field}")

    find_limit = find_limits(find_baseline, measured["python"])
    ratios = find_ratios(measured)
    print(f"cpu: {measured['cpu']}, reference_p50_seconds: {measured['reference_p50_seconds']}")
    limits = [
        (field, measured[field], reference[field] * multiplier)
        for field, multiplier in
        (("ingest_seconds", 1.5), ("peak_rss_bytes", 1.2), ("store_bytes", 1.2))
    ] + [
        (f"{name}_ratio", ratios[name], limit) for name, limit in find_limit.items()
    ]
    failed = False
    for field, value, limit in limits:
        print(f"{field}: measured {value}, limit {limit}")
        if value > limit:
            print(f"Exceeded {field} limit", file=sys.stderr)
            failed = True
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser("measure")
    command.add_argument("--meetings", type=int, required=True)
    command.add_argument("--seed", type=int, required=True)
    command.add_argument("--out", type=Path, required=True)
    comparison = commands.add_parser("check")
    comparison.add_argument("--baseline", type=Path, required=True)
    comparison.add_argument("--find-baseline", type=Path, required=True)
    comparison.add_argument("--current", type=Path, required=True)
    args = parser.parse_args()
    if hasattr(args, "current"):
        try:
            check(args.baseline, args.find_baseline, args.current)
        except (ValueError, OSError, TypeError, KeyError) as error:
            parser.error(str(error))
        sys.exit(0)
    result = measure(args.meetings, args.seed)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
