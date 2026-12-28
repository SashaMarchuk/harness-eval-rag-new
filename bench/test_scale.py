import subprocess
import sys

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
    for path in output.iterdir():
        assert path.read_bytes() == (original / path.name).read_bytes()
        transcript = read_transcript(path)
        assert transcript.utterances
        readers.add(transcript.report.reader)
        lengths.add(len(transcript.utterances))
    assert readers == {"speaker-lines", "webvtt", "srt"}
    assert len(lengths) > 1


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
    record = {
        **scale.metadata(),
        "meetings": meetings,
        "seed": 42,
        "query_count": 100,
        "embedder": "hash",
        "language_mode": "multilingual",
        "ingest_seconds": 3,
        "find_p50_seconds": 1,
        "find_p95_seconds": 2,
        "peak_rss_bytes": 100,
        "store_bytes": 100,
    }
    if meetings == 1000:
        record["incremental"] = {"processed": 10, "unchanged": 990}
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
