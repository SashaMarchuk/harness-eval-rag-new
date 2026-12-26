"""Compare synthetic exports against independently written utterances."""

import argparse
import importlib
import json
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[1]
EXPORTS = ROOT / "tests/fixtures/exports"
RESULTS = SCRIPT.parent / "results/readers"
CANDIDATES = ("current",)
FIELDS = ("speaker", "start_seconds", "end_seconds", "text")


def fixtures():
    data = json.loads((EXPORTS / "expected.json").read_text())
    for name in data:
        path = EXPORTS / name
        if path.parent != EXPORTS or path.resolve() != path or not path.is_file():
            raise ValueError("invalid fixture path")
    return data


def compare(module, data):
    files = {}
    formats = {}
    for name, fixture in sorted(data.items()):
        path = EXPORTS / name
        kind = path.suffix[1:]
        if kind not in module.FORMATS:
            continue
        raw = path.read_bytes()
        expected = fixture["expected"]
        try:
            transcript = module.parse(raw, filename=name, meeting_id=path.stem)
            actual = [[getattr(row, field) for field in FIELDS] for row in transcript.utterances]
        except Exception as error:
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
    args = parser.parse_args()
    data = fixtures()
    names = (args.candidate,) if args.candidate else CANDIDATES
    report = {
        name: compare(importlib.import_module(f"candidates.readers.{name}"), data)
        for name in names
    }
    output = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.check:
        saved = (RESULTS / "comparison.json").read_bytes()
        if args.candidate:
            saved = (json.dumps({args.candidate: json.loads(saved)[args.candidate]},
                                indent=2, sort_keys=True) + "\n").encode()
        if output.encode() != saved:
            parser.error("reader verdicts changed")
    sys.stdout.write(output)


if __name__ == "__main__":
    main()
