"""Compare synthetic exports against independently written utterances."""

import argparse
import importlib
import json
import sys
from pathlib import Path
from time import perf_counter_ns

SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[1]
EXPORTS = ROOT / "tests/fixtures/exports"
RESULTS = SCRIPT.parent / "results/readers"
SUPPORT = {"current": {"srt", "vtt"}, "webvtt": {"vtt"}, "pysrt": {"srt"}, "srt": {"srt"}}
CANDIDATES = tuple(SUPPORT)
FIELDS = ("speaker", "start_seconds", "end_seconds", "text")


def fixtures():
    data = json.loads((EXPORTS / "expected.json").read_text())
    for name in data:
        path = EXPORTS / name
        if path.parent != EXPORTS or path.resolve() != path or not path.is_file():
            raise ValueError("invalid fixture path")
    return data


def compare(module, data, timings=None):
    files = {}
    formats = {}
    for name, fixture in sorted(data.items()):
        path = EXPORTS / name
        kind = path.suffix[1:]
        if kind not in module.FORMATS:
            continue
        raw = path.read_bytes()
        expected = fixture["expected"]
        start = perf_counter_ns()
        try:
            transcript = module.parse(raw, filename=name, meeting_id=path.stem)
            actual = [[getattr(row, field) for field in FIELDS] for row in transcript.utterances]
        except Exception as error:  # noqa: BLE001 - record all third-party parser failures
            files[name] = {"passed": False, "error": type(error).__name__}
        else:
            mismatches = [
                {"row": i, "field": field, "expected": want, "actual": got}
                for i, (left, right) in enumerate(zip(expected, actual), 1)
                for field, want, got in zip(FIELDS, left, right, strict=True)
                if want != got
            ]
            if len(actual) != len(expected):
                mismatches.append({"expected_count": len(expected), "actual_count": len(actual)})
            files[name] = {"passed": not mismatches, "mismatches": mismatches}
        if timings is not None:
            timings[name] = perf_counter_ns() - start
        totals = formats.setdefault(kind, {"attempted": 0, "passed": 0})
        totals["attempted"] += 1
        totals["passed"] += files[name]["passed"]
    for totals in formats.values():
        totals["share"] = totals["passed"] / totals["attempted"]
    return {"files": files, "formats": formats}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", choices=CANDIDATES)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--measure", action="store_true")
    args = parser.parse_args()
    if args.measure and (args.check or args.candidate):
        parser.error("--measure requires the full comparison")
    data = fixtures()
    names = (args.candidate,) if args.candidate else CANDIDATES
    timings = {name: {} for name in names}
    report = {}
    for name in names:
        module = importlib.import_module(f"candidates.readers.{name}")
        report[name] = compare(module, data, timings[name])
    output = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.check:
        saved = (RESULTS / "comparison.json").read_bytes()
        if args.candidate:
            saved = (json.dumps({args.candidate: json.loads(saved)[args.candidate]},
                                indent=2, sort_keys=True) + "\n").encode()
        if output.encode() != saved:
            parser.error("reader verdicts changed")
    if args.measure:
        RESULTS.mkdir(parents=True, exist_ok=True)
        (RESULTS / "comparison.json").write_text(output)
        evidence = {
            "bytes": {name: (EXPORTS / name).stat().st_size for name in data},
            "elapsed_ns": timings,
        }
        (RESULTS / "timings.json").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n")
    sys.stdout.write(output)


if __name__ == "__main__":
    main()
