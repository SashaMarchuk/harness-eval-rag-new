import json
import math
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


def compare(tmp_path, records, current):
    baseline = tmp_path / "baseline.json"
    report = tmp_path / "current.json"
    baseline.write_text(json.dumps(records))
    report.write_text(json.dumps(current))
    return subprocess.run(
        [sys.executable, "bench/scale.py", "check", "--baseline", baseline, "--current", report],
        capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize(("field", "factor"), [
    ("ingest_seconds", 1.5),
    ("find_p95_seconds", 1.5),
    ("peak_rss_bytes", 1.2),
    ("store_bytes", 1.2),
])
def test_ci_floor(tmp_path, field, factor):
    records = json.loads(Path("docs/audit/scale.json").read_text())
    reference = next(row for row in records if row["meetings"] == 1000)
    limit = reference[field] * factor
    boundary = math.floor(limit) if field.endswith("_bytes") else limit
    current = reference | {field: boundary}
    assert compare(tmp_path, records, current).returncode == 0
    current[field] = boundary + 1 if field.endswith("_bytes") else math.nextafter(limit, math.inf)
    result = compare(tmp_path, records, current)
    assert result.returncode == 1
    assert field in result.stderr
    assert str(limit) in result.stdout
    assert str(current[field]) in result.stdout


def test_ci_workload(tmp_path):
    records = json.loads(Path("docs/audit/scale.json").read_text())
    reference = next(row for row in records if row["meetings"] == 1000)
    manual = next(row for row in records if row["meetings"] == 10000)
    manual["ingest_seconds"] = 0.001
    current = reference | {"find_p50_seconds": reference["find_p95_seconds"]}
    assert compare(tmp_path, records, current).returncode == 0
    assert compare(tmp_path, records[::-1], current).returncode == 0
    for change in ({"runner": "local"}, {"architecture": "arm64"}, {"seed": 1},
                   {"query_count": 99}, {"store_bytes": None}):
        assert compare(tmp_path, records, reference | change).returncode == 2
    assert compare(tmp_path, records[:1], reference).returncode == 2
    assert compare(tmp_path, records, manual).returncode == 2
