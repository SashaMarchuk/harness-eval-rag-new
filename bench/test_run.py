import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import run

COMMAND = [sys.executable, "bench/run.py", "--area", "embeddings", "--candidate", "current"]


@pytest.mark.parametrize("folder", ["tests/eval", "tests/eval/bench"])
def test_current_parity(tmp_path, folder):
    env = dict(os.environ, MNV_EMBEDDER="hash", HF_HUB_OFFLINE="1")
    env.pop("MNV_CONFIG", None)
    selected = ["--set", folder] if folder.endswith("bench") else []
    meetings = folder + "/meetings" if selected else "data"
    result = json.loads(subprocess.check_output(COMMAND + selected + ["--json"], env=env))
    store = ["--store", str(tmp_path / "index")]
    subprocess.run(["mnv", "ingest", meetings, "--embedder", "hash", *store], env=env, check=True)
    reference = json.loads(subprocess.check_output(
        ["mnv", "eval", "retrieval", "--gold", folder + "/retrieval-gold.jsonl", *store, "--json"],
        env=env,
    ))
    assert result["n"] == reference["n"]
    for key in run.METRICS:
        assert result["metrics"][key] == reference["metrics"][key]
        assert {r["qid"]: r["metrics"][key] for r in result["rows"]} == {
            r["qid"]: r["metrics"][key] for r in reference["rows"]
        }
    assert bool(result["tags"]) == bool(selected)
    assert result["costs"]["index_bytes"] > 0
    assert result["costs"]["peak_rss_bytes"] > 0


def test_adapter(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run, "CANDIDATES", tmp_path)
    path = tmp_path / "sample" / "local.py"
    path.parent.mkdir()
    monkeypatch.setattr(sys, "argv", ["run", "--area", "sample", "--candidate", "local"])
    path.write_text("PACKAGES = {'absent_module_123': 'extra-lib'}\nimport absent_module_123")
    with pytest.raises(SystemExit) as error:
        run.main()
    assert error.value.code == 2
    output = capsys.readouterr()
    assert not output.out
    assert output.err == (
        "Missing extra-lib. Use uv run --with extra-lib python bench/run.py "
        "--area sample --candidate local\n"
    )
    path.write_text("PACKAGES = {'absent_module_123.sub': 'extra-lib'}")
    monkeypatch.setattr(sys, "argv", [*sys.argv, "--set", "my set", "--json"])
    with pytest.raises(SystemExit) as error:
        run.main()
    assert error.value.code == 2
    assert capsys.readouterr().err == (
        "Missing extra-lib. Use uv run --with extra-lib python bench/run.py "
        "--area sample --candidate local --set 'my set' --json\n"
    )
    monkeypatch.setattr(sys, "argv", sys.argv[:-3])
    path.write_text("PACKAGES = {}\nimport other_missing_module")
    with pytest.raises(ModuleNotFoundError, match="other_missing_module"):
        run.main()
    path.write_text("""
PACKAGES = {}
class Adapter:
    def build(self, meetings, index):
        index.mkdir()
    def query(self, text):
        return []
""")
    run.main()
    assert "query_p95_ms" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["run", "--area", "..", "--candidate", "local"])
    with pytest.raises(SystemExit):
        run.main()


def test_measurements(tmp_path, monkeypatch):
    class Adapter:
        def build(self, meetings, index):
            index.mkdir()
            (index / "file").write_bytes(b"abc")

        def query(self, text):
            return [("a", 1, 1)] if text == "hit" else []

    span = {"meeting_id": "a", "first": 1, "last": 1}
    rows = [
        {"qid": "1", "query": "hit", "relevant": [span], "tags": ["one", "two"]},
        {"qid": "2", "query": "miss", "relevant": [span], "tags": ["two"]},
        {"qid": "3", "query": "empty", "relevant": []},
    ]
    monkeypatch.setattr(run, "perf_counter", iter([0, 2, 2, 3, 3, 5, 5, 9]).__next__)
    report = run.evaluate(Adapter(), tmp_path, tmp_path / "index", rows, [])
    assert report["metrics"]["recall@5"] == 0.5
    assert report["tags"]["one"]["recall@5"] == 1
    assert report["tags"]["two"]["recall@5"] == 0.5
    assert report["excluded"]["mrr@10"] == 1
    costs = report["costs"]
    assert costs["query_p50_ms"] == 2000
    assert costs["query_p95_ms"] == 3800
    assert costs["build_seconds"] == 2
    assert costs["index_bytes"] == 3
    assert costs["extra_bytes"] == 0
    entry = SimpleNamespace(locate=lambda: Path(tmp_path / "index/file"))
    monkeypatch.setattr(run, "distribution", lambda name: SimpleNamespace(files=[entry]))
    assert run.installed_bytes(["a", "b"]) == 3
