"""Temporary: run the real measurement, then the same finds with 20 % more work."""

import json
import statistics
import tempfile
import time
from pathlib import Path

import scale

record = scale.measure(1000, 42)
keys = ("run_id", "commit", "cpu", "python", "image_version", "ingest_seconds",
        "find_p50_seconds", "find_p95_seconds", "reference_p50_seconds")
print("RECORD", json.dumps({key: record[key] for key in keys}))

real = scale.run
extra = record["find_p50_seconds"] * 0.2


def slow(root, *args):
    end = time.perf_counter() + extra
    while args[0] == "find" and time.perf_counter() < end:
        pass
    return real(root, *args)


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    scale.configure(root)
    scale.ingest(root, scale.generate(root / "data", 1000, 42))
    scale.run = slow
    finds, references = scale.latencies(root)
    print("SLOW", json.dumps({
        "find_p50_seconds": statistics.median(finds),
        "find_p95_seconds": sorted(finds)[94],
        "reference_p50_seconds": statistics.median(references),
    }))
