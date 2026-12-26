import json
import os
import subprocess
import sys

import run


def test_reference(tmp_path):
    meetings = tmp_path / "meetings"
    meetings.mkdir()
    (meetings / "demo.txt").write_text("Ada: Red apples.\nBen: Green pears.\n")
    row = {"qid": "fruit", "query": "apples", "tags": ["fruit"], "language": "en",
           "relevant": [{"meeting_id": "demo", "first": 1, "last": 1}]}
    (tmp_path / "retrieval-gold.jsonl").write_text(json.dumps(row))
    config = tmp_path / "config.yaml"
    config.write_text("{}")
    env = dict(os.environ, MNV_CONFIG=str(config), MNV_EMBEDDER="hash", HF_HUB_OFFLINE="1")

    def report(area):
        return json.loads(subprocess.check_output([
            sys.executable, "bench/run.py", "--area", area, "--candidate", "current",
            "--set", str(tmp_path), "--json",
        ], env=env, cwd=run.ROOT))

    reference, actual = report("embeddings"), report("chunking")
    for result in (reference, actual):
        costs = result.pop("costs")
        assert costs.keys() == {"build_seconds", "query_p50_ms", "query_p95_ms",
                                "peak_rss_bytes", "extra_bytes", "index_bytes"}
        assert costs["extra_bytes"] == 0
    assert actual == reference
    assert actual["n"] == 1 and "fruit" in actual["tags"]
