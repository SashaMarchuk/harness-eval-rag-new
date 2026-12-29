"""Measure citation accuracy on BEN-001 without running retrieval."""

import json
import os
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from mnv.find import open_find_store, select_citation, store_ref
from mnv.retrieval_eval import read_gold
from mnv.semantic import open_store_embedder
from mnv.store import ingest

BENCH = Path(__file__).resolve().parents[1] / "tests/eval/bench"


def measure(conn, questions):
    counts = {"questions": len(questions), "excluded": 0, "first": 0, "nearest": 0}
    with open_store_embedder(conn, quiet=True) as backend:
        for row in questions:
            passages = row["relevant"]
            meeting = passages[0]["meeting_id"]
            if any(span["meeting_id"] != meeting for span in passages):
                raise ValueError("Expected one meeting per question")
            windows = conn.execute(
                "SELECT w.window_id, list(u.position ORDER BY u.position) "
                "FROM windows w JOIN utterances u ON u.meeting_id = w.meeting_id "
                "AND list_contains(u.window_ids, w.window_id) WHERE w.meeting_id = ? "
                "GROUP BY w.window_id, w.position ORDER BY w.position",
                [meeting],
            ).fetchall()
            for window, members in windows:
                relevant = set()
                for span in passages:
                    positions = range(span["first"], span["last"] + 1)
                    if set(positions).issubset(members):
                        relevant.update(positions)
                if not relevant:
                    continue
                vector = backend.embed_query(row["query"])
                citation = select_citation(conn, meeting, "window", window, vector)
                counts["first"] += members[0] in relevant
                counts["nearest"] += citation.position in relevant
                break
            else:
                counts["excluded"] += 1
    return counts


def benchmark():
    if os.getenv("HF_HUB_OFFLINE") != "1":
        raise SystemExit("Set HF_HUB_OFFLINE=1 to use cached model weights")
    questions = read_gold(BENCH / "retrieval-gold.jsonl")
    with TemporaryDirectory() as directory:
        store = Path(directory) / "index"
        ingest(BENCH / "meetings", store, "model2vec")
        with closing(open_find_store(store_ref(store))) as conn:
            return measure(conn, questions)


if __name__ == "__main__":
    print(json.dumps(benchmark()))
