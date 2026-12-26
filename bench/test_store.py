import argparse
import json
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest
import run
from candidates.store.common import NativeAdapter, matches_reference


def test_reference(monkeypatch):
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    reports = []
    for area in ("embeddings", "store"):
        result = subprocess.check_output([
            sys.executable, "bench/run.py", "--area", area, "--candidate", "current", "--json"
        ])
        reports.append(json.loads(result))
    assert matches_reference(*reports)


def test_missing_extra(monkeypatch, capsys):
    monkeypatch.setattr(run.importlib.util, "find_spec", lambda name: None)
    with pytest.raises(SystemExit) as error:
        run.load_adapter(SimpleNamespace(area="store", candidate="faiss"), argparse.ArgumentParser())
    assert error.value.code == 2
    assert "uv run --with faiss-cpu " in capsys.readouterr().err


def test_native_path(tmp_path, monkeypatch):
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    monkeypatch.delenv("MNV_CONFIG", raising=False)

    class Fixture(NativeAdapter):
        def build_index(self, path, vectors):
            self.vectors = vectors

        def scores(self, query):
            return enumerate(self.vectors @ query)

    adapter = Fixture()
    adapter.build(run.ROOT / "data", tmp_path / "index")
    assert adapter.query("database")
    assert adapter.query("") == [
        (key.split("#")[0], *adapter.positions["window", key])
        for key in sorted(adapter.keys)[:10]
    ]
    assert adapter.vectors.dtype == np.float32


def test_lexical_only_hit(tmp_path, monkeypatch):
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    meetings = tmp_path / "meetings"
    meetings.mkdir()
    for i in range(55):
        word = "orchid" if i == 54 else "garden"
        (meetings / f"meeting-{i:02}.txt").write_text(f"Title {i}\nAlice: {word} {i}\n")

    class ZeroScores(NativeAdapter):
        def build_index(self, path, vectors):
            pass

        def scores(self, query):
            return reversed(list(enumerate(np.zeros(len(self.keys)))))

    adapter = ZeroScores()
    adapter.build(meetings, tmp_path / "index")
    assert "meeting-54" in {hit[0] for hit in adapter.query("orchid")}


@pytest.mark.parametrize("field", ["rows", "tags", "excluded", "metrics", "n"])
def test_parity(field):
    report = {
        "rows": [{"qid": "a", "metrics": {"recall@5": None}}],
        "tags": {}, "excluded": 1, "metrics": {}, "n": 1,
    }
    assert matches_reference(report, dict(report, costs={}))
    assert not matches_reference(report, {**report, field: [] if field == "rows" else None})
