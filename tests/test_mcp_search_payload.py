import subprocess
import sys
from pathlib import Path

import duckdb
import numpy as np
import pytest

from mnv.embeddings import HashEmbedder
from mnv.semantic import semantic_search
from mnv.store import STORE_FILE

MNV = Path(sys.executable).with_name("mnv")
PROJECTIONS = {
    "utterance": "SELECT meeting_id, segment_id, speaker, start_seconds, text, embedding "
    "FROM utterances WHERE utterance_id = ?",
    "segment": "SELECT meeting_id, meeting_id, speakers, start_seconds, text, embedding "
    "FROM segments WHERE segment_id = ?",
    "meeting": "SELECT meeting_id, NULL, participants, 0, summary, embedding "
    "FROM meetings WHERE meeting_id = ?",
}


def test_search_payload_matches_cli(retrieval_store):
    from mnv.mcp_search import search_payload

    result = subprocess.run(
        [
            MNV,
            "semantic",
            "status page",
            "--store",
            str(retrieval_store),
            "--layer",
            "all",
            "--limit",
            "5",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    cli_ids = [line.split("\t")[2] for line in result.stdout.splitlines()]
    payload = search_payload(retrieval_store, "status page", "all", 5)
    assert result.stderr == ""
    assert len(cli_ids) == 5
    assert [hit["id"] for hit in payload["results"]] == cli_ids


@pytest.mark.parametrize("layer", PROJECTIONS)
def test_search_payload_metadata(retrieval_store, layer):
    hits = semantic_search(retrieval_store, "status page", layer, 3)
    with duckdb.connect(str(retrieval_store / STORE_FILE), read_only=True) as conn:
        source = [conn.execute(PROJECTIONS[layer], [hit.item_id]).fetchone() for hit in hits]

    assert len(source) == 3
    assert getattr(hits[0], "meeting_id", None) == source[0][0]

    from mnv.mcp_search import search_payload

    query_vector = HashEmbedder().embed(["status page"])[0]
    payload = search_payload(retrieval_store, "status page", layer, 3)
    assert len(payload["results"]) == 3
    for hit, item, row in zip(hits, payload["results"], source, strict=True):
        meeting_id, parent_id, speakers, start, text, vector = row
        assert speakers and text
        seconds, minutes = start % 60, start // 60
        expected_score = float(np.dot(vector, query_vector))
        speakers_field = "speaker" if layer == "utterance" else "speakers"
        assert item == {
            "id": hit.item_id,
            "layer": layer,
            "meeting_id": meeting_id,
            "score": expected_score,
            "start_seconds": start,
            "start_time": f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02}",
            "parent_id": parent_id,
            "text": text[:300],
            speakers_field: speakers,
        }
        assert type(item["start_seconds"]) is int
        assert type(item["score"]) is float
    assert any(item["score"] != round(item["score"], 3) for item in payload["results"])

    if layer == "meeting":
        assert any(hit.label == "Weekly sync — 2026-11-03" for hit in hits)
