import subprocess
import sys
from pathlib import Path

import pytest

from mnv.cli import main
from mnv.embeddings import Model2VecEmbedder

DATA = Path(__file__).resolve().parents[1] / "data"
MNV = Path(sys.executable).with_name("mnv")
BATCH = ["batch job opened a connection per row", "--layer", "utterance", "--limit", "1"]
BATCH_ID = "2026-11-17-incident-retro#u0002"


@pytest.fixture
def store(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0
    capsys.readouterr()
    return tmp_path / "index"


def test_batch_job_console(store):
    result = subprocess.run([MNV, "semantic", *BATCH], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    line, = result.stdout.splitlines()
    assert line.split("\t")[:3] == ["1", "utterance", BATCH_ID]


def test_stored_hash_overrides_environment(store, monkeypatch, capsys):
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda *a, **kw: pytest.fail("loaded model"))
    assert main(["semantic", *BATCH]) == 0
    assert BATCH_ID in capsys.readouterr().out
