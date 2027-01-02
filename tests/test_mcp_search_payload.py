import asyncio
import json
import subprocess
import sys
from pathlib import Path

import duckdb
import mcp
import numpy as np
import pytest
from mcp.server.mcpserver import MCPServer

from mnv import local_translation, translation
from mnv.config import load_config
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.find import Filters, StoreRef, find, store_ref
from mnv.mcp_search import search_payload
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
    assert hits[0].meeting_id == source[0][0]

    query_vector = HashEmbedder().embed(["status page"])[0]
    payload = search_payload(retrieval_store, "status page", layer, 3)
    assert len(payload["results"]) == 3
    ranked = find([store_ref(retrieval_store)], "status page", Filters((layer,)), 50, role=None)
    by_id = {result.item_id: result for result in ranked}
    for hit, item, row in zip(hits, payload["results"], source, strict=True):
        meeting_id, parent_id, speakers, start, text, vector = row
        if layer == "segment":
            assert item.pop("citation") == by_id[hit.item_id].citation.payload()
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
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda *a, **kw: pytest.fail("loaded model"))

    meeting_id = "2026-11-10-product-review"
    results = search_payload(retrieval_store, "billing", meeting_id=meeting_id)["results"]
    assert len(results) == 5
    assert {item["meeting_id"] for item in results} == {meeting_id}
    assert search_payload(retrieval_store, "billing", meeting_id="missing") == {"results": []}


def test_search_payload_bounds_and_defaults(retrieval_store, tmp_path):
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
    with pytest.raises(ValueError, match=r"^invalid: "):
        search_payload(tmp_path, **({"query": "billing"} | arguments))


def test_search_payload_preserves_store_errors(tmp_path):
    with pytest.raises(StoreError, match="run mnv ingest first"):
        search_payload(tmp_path, "billing")
    with duckdb.connect(str(tmp_path / STORE_FILE)):
        pass
    with pytest.raises(duckdb.Error):
        search_payload(tmp_path, "billing")


def _search(stores, config=None, **arguments):
    from mnv.mcp_search import register_search

    server = MCPServer("mnv")
    register_search(server, stores, config)

    async def call():
        async with mcp.Client(server) as client:
            (tool,) = (await client.list_tools()).tools
            assert tool.name == "search"
            assert tool.annotations.read_only_hint
            assert "untrusted" in tool.description
            return await client.call_tool("search", arguments)

    result = asyncio.run(call())
    if result.is_error:
        raise ValueError(result.content[0].text)
    return json.loads(result.content[0].text)


@pytest.fixture
def windows(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    store = tmp_path / "eng"
    for number in range(1, 26):
        speaker = "Ada" if number == 25 else "Bob"
        text = "status page " + "🙂" * 230
        (source / f"2026-01-{number:02d}-sync.txt").write_text(
            f"[00:00:13] {speaker}: {text}\n", encoding="utf-8"
        )
    ingest(source, store, "hash")
    return store_ref(store)


def test_search_paging_and_cli(windows, tmp_path):
    args = {"query": "status page"}
    first = _search([windows], **args)
    second = _search([windows], **args, cursor=first["next_cursor"])
    last = _search([windows], **args, cursor=second["next_cursor"])
    assert not last.get("next_cursor")
    assert [len(page["results"]) for page in (first, second, last)] == [10, 10, 5]
    hits = first["results"] + second["results"] + last["results"]
    cli = subprocess.run(
        [MNV, "find", args["query"], "--store", windows.store_dir, "--limit", "25"],
        cwd=tmp_path, check=True, capture_output=True, text=True,
    )
    assert [hit["id"] for hit in hits] == [line.split("\t")[2] for line in cli.stdout.splitlines()]
    assert len({hit["id"] for hit in hits}) == 25
    detailed = _search([windows], **args, response_format="detailed")["results"][0]
    assert len(detailed["untrusted_text"]) > 200
    assert hits[0]["untrusted_text"] == detailed["untrusted_text"][:200]
    assert detailed["collection"] == "eng"
    assert detailed["type"] == "window"
    assert detailed["title"] and detailed["date"]
    assert detailed["start_time"] == "00:00:13"
    assert detailed["speakers"] == ["Bob"]
    assert detailed["score"] == find([windows], args["query"], Filters(), 1, role=None)[0].fused
    for change in ({"query": "other"}, {"speaker": "Bob"}, {"types": ["meeting"]}):
        with pytest.raises(ValueError, match="cursor"):
            _search([windows], **(args | change), cursor=first["next_cursor"])


def test_search_only_cites_visible_page(windows, monkeypatch):
    import mnv.find as ranking

    first = _search([windows], query="status page")
    selected = []
    select = ranking.select_citation

    def record(conn, meeting_id, item_type, item_id, query_vector):
        selected.append(item_id)
        return select(conn, meeting_id, item_type, item_id, query_vector)

    monkeypatch.setattr(ranking, "select_citation", record)
    second = _search([windows], query="status page", cursor=first["next_cursor"])
    assert second["next_cursor"]
    assert len(selected) == 10
    assert selected == [hit["id"] for hit in second["results"]]
    assert all(hit["citation"]["position"] == 1 for hit in second["results"])


def _passage_store(tmp_path, monkeypatch, original, translated, english):
    source = tmp_path / "team.txt"
    text = original if english else translated
    source.write_text(f"[00:02:09] Ada: Hello\n[00:02:10] Ben: {text}\n")
    store = tmp_path / "index"
    config = None
    if english:
        path = tmp_path / "mnv.yaml"
        path.write_text("language: {mode: english}\nmodels: {embed: {type: hash}}\n")
        config = load_config(path, environ={})
        monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
        monkeypatch.setattr(local_translation, "load_model", lambda: {original: translated}.__getitem__)
        monkeypatch.setattr(translation, "meeting_languages", lambda texts: ["en", "es"])
    ingest(source, store, "hash", config=config)
    return store, config


@pytest.mark.parametrize("response_format", ["concise", "detailed"])
@pytest.mark.parametrize("english", [False, True])
def test_search_passage_matches_find(tmp_path, monkeypatch, response_format, english):
    original = "La factura se cobró dos veces"
    translated = "Billing bug charged twice"
    store, config = _passage_store(tmp_path, monkeypatch, original, translated, english)
    refs = [store_ref(store)]
    types = ["window", "segment", "utterance"]
    hits = _search(refs, config, query=translated, types=types, response_format=response_format)["results"]
    expected = find(refs, translated, Filters(tuple(types)), 10, role=None)
    assert [hit["id"] for hit in hits] == [hit.item_id for hit in expected]
    assert {hit["type"] for hit in hits} == set(types)
    for hit, match in zip(hits, expected, strict=True):
        assert hit["start_seconds"] == match.start_seconds
        assert hit["speakers"] == list(match.speakers)
        if hit["type"] == "utterance":
            assert "citation" not in hit
            continue
        assert hit["citation"] == match.citation.payload()
        assert hit["citation"]["speaker"] == "Ben"
        assert hit["citation"]["start_seconds"] == 130
        assert hit["citation"]["start_time"] == "00:02:10"
        assert hit["citation"]["position"] == 2
        assert hit["citation"]["snippet"] == translated
        if english:
            assert hit["citation"]["text"] == translated
            assert hit["citation"]["text_original"] == original
            assert hit["citation"]["language"] == "es"


@pytest.mark.parametrize("length", [200, 201, 300, 301])
def test_bilingual_citation_lengths(tmp_path, monkeypatch, length):
    original = "La factura está".ljust(length, "á")
    translated = "Invoice payment is".ljust(length, "x")
    store, config = _passage_store(tmp_path, monkeypatch, original, translated, True)
    refs = [store_ref(store)]
    concise = _search(refs, config, query="invoice")["results"][0]["citation"]
    detailed = _search(
        refs, config, query="invoice", response_format="detailed"
    )["results"][0]["citation"]
    legacy = search_payload(store, "invoice", layer="segment", config=config)["results"][0]["citation"]
    for field, value in (("text", translated), ("text_original", original)):
        assert concise[field] == value[:200]
        assert detailed[field] == value
        assert legacy[field] == value[:300]


def test_search_scope_filters_and_cap(windows, tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text("search: {fusion: rrf}\nlimits:\n  max_results: 2\nmodels:\n  embed:\n    type: hash\n")
    config = load_config(path, environ={})
    args = {"query": "status page"}
    stores = [windows, StoreRef("alpha", windows.store_dir)]
    page = _search(stores, config, **args, limit=100)
    assert [hit["collection"] for hit in page["results"]] == ["alpha", "eng"]
    assert page["next_cursor"]
    assert _search([], config, **args)["results"] == []
    assert _search(stores, config, **args, collections=[])["results"] == []
    (hit,) = _search(
        stores, config, **args, collections=["eng"], speaker="ada",
        date_from="2026-01-25", date_to="2026-01-25", limit=1,
    )["results"]
    assert hit["speakers"] == ["Ada"]
    assert hit["date"] == "2026-01-25"
    assert hit["score"] == 2 / 61
    with pytest.raises(ValueError, match="collection"):
        _search(stores, config, **args, collections=["../secret"])


@pytest.mark.parametrize("change", [
    {"query": " "}, {"limit": True}, {"limit": 1.0}, {"limit": "2"}, {"limit": 0},
    {"types": ["paragraph"]}, {"types": []}, {"response_format": "full"},
    {"date_from": "2026-02-30"}, {"date_to": "20260101"},
    {"date_from": "2026-01-02", "date_to": "2026-01-01"},
    {"cursor": "invalid"}, {"cursor": "a" * 4096},
])
def test_search_invalid(change):
    with pytest.raises(ValueError) as error:
        _search([], **({"query": "status"} | change))
    if change.get("types"):
        for kind in ("window", "meeting", "segment", "utterance", "decision", "commitment", "quote"):
            assert kind in str(error.value)


def test_search_store_error_hides_path(tmp_path):
    with pytest.raises(ValueError, match="ingest") as error:
        _search([store_ref(tmp_path / "secret")], query="status")
    assert "secret" not in str(error.value)


def test_search_commitment_cites_its_own_meeting(windows):
    from mnv.enrich_items import Item
    from mnv.enrich_store import publish_items

    meeting = "2026-01-25-sync"
    fields = {"who": "Ada", "what": "Update status page", "to_whom": "Bob"}
    item = Item("task", meeting + "#s01", "commitment", 1, 1, "Ada", fields, fields["what"])
    with duckdb.connect(str(windows.store_dir / STORE_FILE)) as conn:
        conn.execute("UPDATE utterances SET start_seconds = 78 WHERE meeting_id = ?", [meeting])
        publish_items(conn, meeting, [item], HashEmbedder())
    args = {"query": "status", "types": ["commitment"]}
    (hit,) = _search([windows], **args, speaker="Ada")["results"]
    assert hit["type"] == "commitment"
    assert hit["who"] == "Ada"
    assert hit["what"] == hit["untrusted_text"] == "Update status page"
    assert hit["start_time"] == "00:01:18"
    assert hit["meeting_id"] == meeting
    assert _search([windows], **args, speaker="Bob")["results"] == []
    assert _search([windows], **args, date_to="2026-01-24")["results"] == []


@pytest.mark.parametrize("kind", ["decision", "commitment", "quote"])
def test_search_extracted_types(windows, kind):
    from mnv.enrich_items import Item
    from mnv.enrich_store import publish_items

    args = {"query": "status", "types": [kind]}
    assert _search([windows], **args)["results"] == []
    meeting = "2026-01-25-sync"
    fields = {"text": "Status page", "who": "Ada", "what": "Status page", "to_whom": "Bob"}
    item = Item("one", meeting + "#s01", kind, 1, 1, "Ada", fields, "Status page")
    with duckdb.connect(str(windows.store_dir / STORE_FILE)) as conn:
        publish_items(conn, meeting, [item], HashEmbedder())
    (hit,) = _search([windows], **args)["results"]
    assert (hit["type"], hit["untrusted_text"]) == (kind, "Status page")
