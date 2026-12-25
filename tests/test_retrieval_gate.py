"""Offline retrieval fixture and live CI check."""

import json
from pathlib import Path

import duckdb
import pytest

from mnv.cli import main
from mnv.store import STORE_FILE

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "tests/eval/retrieval-gold.jsonl"


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    store = tmp_path_factory.mktemp("retrieval") / "index"
    assert main(["ingest", str(ROOT / "data"), "--embedder", "hash", "--store", str(store)]) == 0
    return store


def test_gold_parity(index):
    with duckdb.connect(str(index / STORE_FILE), read_only=True) as conn:
        positions = {
            uid: (meeting, position)
            for uid, meeting, position in conn.execute(
                "SELECT utterance_id, meeting_id, position FROM utterances"
            ).fetchall()
        }
    legacy = json.loads(GOLD.with_name("retrieval.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in GOLD.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == len(legacy) == 20
    for number, (row, question) in enumerate(zip(rows, legacy, strict=True), 1):
        meeting, position = positions[question["utterance_id"]]
        assert meeting == question["meeting_id"]
        assert row == {
            "qid": f"q{number:02}",
            "query": question["question"],
            "relevant": [{"meeting_id": meeting, "first": position, "last": position}],
        }


def test_live_baseline(index, capsys):
    capsys.readouterr()
    assert main(["eval", "retrieval", "--gold", str(GOLD), "--store", str(index), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["n"] == 20
    assert all(count == 0 for count in report["excluded"].values())
    print(report["metrics"])
