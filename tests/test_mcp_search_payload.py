import subprocess
import sys
from pathlib import Path

import duckdb
import numpy as np
import pytest

from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.semantic import semantic_search
from mnv.store import STORE_FILE, StoreError, ingest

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


@pytest.mark.parametrize(
    ("layer", "expected_id"),
    [
        ("utterance", "2026-11-10-product-review#u0001"),
        ("segment", "2026-11-10-product-review#s01"),
        ("meeting", "2026-11-10-product-review"),
        ("all", "2026-11-10-product-review"),
    ],
)
def test_filter_precedes_limit(retrieval_store, layer, expected_id):
    from mnv.mcp_search import search_payload

    meeting_id = "2026-11-10-product-review"
    (unfiltered,) = search_payload(retrieval_store, "the", layer=layer, limit=1)["results"]
    assert unfiltered["meeting_id"] == "2026-11-03-weekly-sync"
    assert unfiltered["score"] == 0

    (filtered,) = search_payload(
        retrieval_store, "the", layer=layer, limit=1, meeting_id=meeting_id
    )["results"]
    assert filtered["meeting_id"] == meeting_id
    assert filtered["id"] == expected_id
    assert filtered["score"] == unfiltered["score"]


def test_search_payload_uses_stored_backend(retrieval_store, monkeypatch):
    from mnv.mcp_search import search_payload

    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda *a, **kw: pytest.fail("loaded model"))

    meeting_id = "2026-11-10-product-review"
    results = search_payload(retrieval_store, "billing", meeting_id=meeting_id)["results"]
    assert len(results) == 5
    assert {item["meeting_id"] for item in results} == {meeting_id}
    assert search_payload(retrieval_store, "billing", meeting_id="missing") == {"results": []}


def test_search_payload_bounds_and_defaults(retrieval_store, tmp_path):
    from mnv.mcp_search import search_payload

    defaults = search_payload(retrieval_store, "status page")
    assert defaults == search_payload(retrieval_store, "status page", "all", 5, None)
    assert len(defaults["results"]) == 5
    for limit in (1, 20):
        assert len(search_payload(retrieval_store, "status page", limit=limit)["results"]) == limit

    source = tmp_path / "O'Neil.txt"
    text = "З🙂" * 151
    source.write_text(f"[00:00:13] Omar: {text}\n", encoding="utf-8")
    ingest(source, retrieval_store, "hash")

    (item,) = search_payload(retrieval_store, "the", layer="utterance", meeting_id=source.stem)[
        "results"
    ]
    assert item["id"] == f"{source.stem}#u0001"
    assert item["text"] == text[:300]
    (hit,) = semantic_search(retrieval_store, "the", "utterance", 5, meeting_id=source.stem)
    assert hit.text == text


@pytest.mark.parametrize(
    "arguments",
    [
        {"query": ""},
        {"query": "  \t\n"},
        {"layer": "words"},
        {"limit": 0},
        {"limit": 21},
        {"limit": True},
        {"limit": 1.0},
        {"limit": "2"},
    ],
)
def test_search_payload_rejects_invalid_input_before_store(tmp_path, arguments):
    from mnv.mcp_search import search_payload

    with pytest.raises(ValueError, match=r"^invalid: "):
        search_payload(tmp_path, **({"query": "billing"} | arguments))


def test_search_payload_preserves_store_errors(tmp_path):
    from mnv.mcp_search import search_payload

    with pytest.raises(StoreError, match="run mnv ingest first"):
        search_payload(tmp_path, "billing")
    with duckdb.connect(str(tmp_path / STORE_FILE)):
        pass
    with pytest.raises(duckdb.Error):
        search_payload(tmp_path, "billing")
