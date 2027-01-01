import json
import math
import statistics
import subprocess
import sys
from pathlib import Path

import pytest
import scale

from mnv.ingest import read_transcript


def test_deterministic(tmp_path):
    output = tmp_path / "meetings"
    command = [
        sys.executable, "bench/generate.py", "--meetings", "12", "--seed", "42",
        "--out", str(output),
    ]
    subprocess.run(command, check=True)
    original = output.rename(tmp_path / "first")
    subprocess.run(command, check=True)
    assert len(list(output.iterdir())) == 12
    assert sorted(p.name for p in output.iterdir()) == sorted(p.name for p in original.iterdir())
    readers = set()
    lengths = set()
    opening_questions = set()
    for path in output.iterdir():
        assert path.read_bytes() == (original / path.name).read_bytes()
        transcript = read_transcript(path)
        assert transcript.utterances
        readers.add(transcript.report.reader)
        lengths.add(len(transcript.utterances))
        opening_questions.add(transcript.utterances[0].text.partition(" Project")[0])
    assert readers == {"speaker-lines", "webvtt", "srt"}
    assert len(lengths) > 1
    assert opening_questions == {
        "Can we confirm the budget for the next release?",
        "Чи можемо ми підтвердити бюджет на наступний випуск?",
        "¿Podemos confirmar el presupuesto para la próxima versión?",
    }


def test_smoke(tmp_path):
    files = scale.generate(tmp_path / "data", 3, 42)
    scale.configure(tmp_path)
    assert scale.ingest(tmp_path, files) == {p.stem for p in files}
    assert "budget" in scale.run(tmp_path, "find", "budget", "--store", "index").lower()


def test_incremental(tmp_path):
    files = scale.generate(tmp_path / "data", 1000, 42)
    scale.configure(tmp_path)
    assert scale.ingest(tmp_path, files) == {p.stem for p in files}
    assert scale.incremental(tmp_path, files) == {"processed": 10, "unchanged": 990}


@pytest.mark.parametrize("meetings", [1000, 10000])
def test_audit(meetings):
    records = json.loads(Path("docs/audit/scale.json").read_text())
    record = next(row for row in records if row["meetings"] == meetings)
    assert record["run_id"] == "52209414820"
    assert record["commit"] == "a08429bb73d88fb631c3068cd371fd4bf8e1fc9e"
    assert record["runner"] == "ubuntu-latest"
    assert record["architecture"] == "x86_64"
    assert record["seed"] == 42
    scale.validate(record)
    for key in record:
        with pytest.raises(ValueError):
            scale.validate({k: v for k, v in record.items() if k != key})
    for invalid in (
        {"query_count": 99}, {"store_bytes": -1}, {"peak_rss_bytes": 0},
        {"find_p95_seconds": float("nan")}, {"ingest_seconds": 0},
        {"find_p50_seconds": 3}, {"commit": "unknown"},
    ):
        with pytest.raises(ValueError):
            scale.validate(record | invalid)


AUDIT = Path("docs/audit/scale.json")
FIND_RUNS = json.loads(Path("docs/audit/scale-find.json").read_text())


def reference_record():
    """The audited 1,000-meeting record with the find latency of the recorded runs."""
    record = next(row for row in json.loads(AUDIT.read_text()) if row["meetings"] == 1000)
    return record | {"reference_p50_seconds": 1.0} | {
        f"{name}_seconds": statistics.median(scale.find_ratios(run)[name] for run in FIND_RUNS)
        for name in ("find_p50", "find_p95")
    }


def compare(tmp_path, records, current, find_runs=FIND_RUNS):
    baseline = tmp_path / "baseline.json"
    find_baseline = tmp_path / "find.json"
    report = tmp_path / "current.json"
    baseline.write_text(json.dumps(records))
    find_baseline.write_text(json.dumps(find_runs))
    report.write_text(json.dumps(current))
    return subprocess.run(
        [sys.executable, "bench/scale.py", "check", "--baseline", baseline,
         "--find-baseline", find_baseline, "--current", report],
        capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize(("field", "printed", "factor"), [
    ("ingest_seconds", "ingest_seconds", 1.5),
    ("find_p50_seconds", "find_p50_ratio", 1.1),
    ("find_p95_seconds", "find_p95_ratio", 1.5),
    ("peak_rss_bytes", "peak_rss_bytes", 1.2),
    ("store_bytes", "store_bytes", 1.2),
])
def test_ci_floor(tmp_path, field, printed, factor):
    records = json.loads(AUDIT.read_text())
    reference = reference_record()
    if field == "find_p50_seconds":
        reference["find_p95_seconds"] = reference[field] * 1.2
    limit = reference[field] * factor
    boundary = math.floor(limit) if field.endswith("_bytes") else limit
    current = reference | {field: boundary}
    assert compare(tmp_path, records, current).returncode == 0
    current[field] = boundary + 1 if field.endswith("_bytes") else math.nextafter(limit, math.inf)
    result = compare(tmp_path, records, current)
    assert result.returncode == 1
    assert printed in result.stderr
    assert str(limit) in result.stdout
    assert str(current[field]) in result.stdout


def test_recorded_find_runs():
    assert len(FIND_RUNS) == 10
    assert len({run["commit"] for run in FIND_RUNS}) == 1
    assert len({run["cpu"] for run in FIND_RUNS}) > 1


@pytest.mark.parametrize("run", FIND_RUNS, ids=lambda run: run["cpu"])
def test_slower_find_fails_on_every_recorded_machine(tmp_path, monkeypatch, run):
    """The clock is simulated: the find takes its recorded time, then 20 % more."""
    clock = 0.0
    slowdown = 1.0

    def advance(seconds):
        nonlocal clock
        clock += seconds
        return ""

    monkeypatch.setattr(scale.time, "perf_counter", lambda: clock)
    monkeypatch.setattr(
        scale, "run", lambda *args: advance(run["find_p50_seconds"] * slowdown)
    )
    monkeypatch.setattr(scale, "execute", lambda *args: advance(run["reference_p50_seconds"]))

    def measured():
        finds, references = scale.latencies(tmp_path)
        assert (len(finds), len(references)) == (100, 50)
        return reference_record() | {
            "find_p50_seconds": statistics.median(finds),
            "find_p95_seconds": max(finds),
            "reference_p50_seconds": statistics.median(references),
        }

    records = json.loads(AUDIT.read_text())
    assert compare(tmp_path, records, measured()).returncode == 0
    slowdown = 1.2
    result = compare(tmp_path, records, measured())
    assert result.returncode == 1
    assert "find_p50_ratio" in result.stderr


def test_reference_runs(tmp_path):
    assert scale.execute(tmp_path, sys.executable, "-c", scale.REFERENCE) == ""


def test_ci_workload(tmp_path):
    records = json.loads(AUDIT.read_text())
    reference = reference_record()
    manual = next(row for row in records if row["meetings"] == 10000)
    manual["ingest_seconds"] = 0.001
    assert compare(tmp_path, records, reference).returncode == 0
    assert compare(tmp_path, records[::-1], reference).returncode == 0
    for change in ({"runner": "local"}, {"architecture": "arm64"}, {"seed": 1},
                   {"query_count": 99}, {"store_bytes": None}, {"reference_p50_seconds": 0},
                   {"reference_p50_seconds": None}):
        assert compare(tmp_path, records, reference | change).returncode == 2
    assert compare(tmp_path, records[:1], reference).returncode == 2
    assert compare(tmp_path, records, manual | {"reference_p50_seconds": 1.0}).returncode == 2


@pytest.mark.parametrize("field", list(FIND_RUNS[0]))
@pytest.mark.parametrize("invalid", [None, float("nan"), float("inf"), 0, -1, ""])
def test_invalid_find_baseline(tmp_path, field, invalid):
    path = tmp_path / "find.json"
    for runs in (
        [run | {field: invalid} for run in FIND_RUNS],
        [*FIND_RUNS[:9], FIND_RUNS[9] | {field: invalid}],
        [*FIND_RUNS[:9], {k: v for k, v in FIND_RUNS[9].items() if k != field}],
    ):
        path.write_text(json.dumps(runs))
        with pytest.raises(ValueError, match=f"Invalid {field}"):
            scale.find_limits(path, "3.11.18")


def test_find_baseline_guards_the_check(tmp_path):
    records = json.loads(AUDIT.read_text())
    reference = reference_record()
    slow = reference | {"find_p50_seconds": reference["find_p50_seconds"] * 10,
                        "find_p95_seconds": reference["find_p95_seconds"] * 10}
    nan = [run | {"find_p50_seconds": math.nan, "find_p95_seconds": math.nan} for run in FIND_RUNS]
    result = compare(tmp_path, records, slow, find_runs=nan)
    assert result.returncode == 2
    assert "Invalid find_p50_seconds" in result.stderr
    for runs in ([], FIND_RUNS[:9], [*FIND_RUNS, FIND_RUNS[0]], {}):
        result = compare(tmp_path, records, reference, find_runs=runs)
        assert result.returncode == 2
        assert "Expected ten recorded find runs" in result.stderr


def test_find_baseline_python(tmp_path):
    records = json.loads(AUDIT.read_text())
    reference = reference_record()
    assert compare(tmp_path, records, reference | {"python": "3.11.99"}).returncode == 0
    for python in ("3.12.1", "3.1.1", "4.11.18"):
        result = compare(tmp_path, records, reference | {"python": python})
        assert result.returncode == 2
        assert "record the baseline again" in result.stderr
