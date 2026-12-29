import asyncio
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import duckdb
import mcp
import pytest
from mcp.types import TextContent

from mnv.embeddings import HashEmbedder
from mnv.mcp_fetch import fetch_payload
from mnv.mcp_search import search_payload
from mnv.mcp_server import create_server
from mnv.store import STORE_FILE, ingest, open_store_reader

MNV = Path(sys.executable).with_name("mnv")
WEEKLY_MEETING = "2026-11-03-weekly-sync"
PRODUCT_MEETING = "2026-11-10-product-review"
INCIDENT_UTTERANCE = "2026-11-17-incident-retro#u0002"
TOPICS = Path(__file__).resolve().parent / "fixtures" / "topics.txt"
TOPICS_MEETING = "topics"
SEARCH_ROWS = {
    "utterance": "SELECT meeting_id, segment_id, speaker, start_seconds, text, embedding "
    "FROM utterances WHERE utterance_id = ?",
    "segment": "SELECT meeting_id, meeting_id, speakers, start_seconds, text, embedding "
    "FROM segments WHERE segment_id = ?",
    "meeting": "SELECT meeting_id, NULL, participants, 0, summary, embedding "
    "FROM meetings WHERE meeting_id = ?",
}
FETCH_ROWS = {
    "meeting": "SELECT * EXCLUDE (embedding) FROM meetings WHERE meeting_id = ?",
    "segment": "SELECT * EXCLUDE (embedding) FROM segments WHERE segment_id = ?",
    "utterance": "SELECT * EXCLUDE (embedding) FROM utterances WHERE utterance_id = ?",
}


def _first_text(result):
    assert result.content, result
    content = result.content[0]
    assert isinstance(content, TextContent), content
    return content.text


async def _call(client, tool, **arguments):
    result = await client.call_tool(tool, arguments)
    assert result.is_error is False, result
    payload = json.loads(_first_text(result))
    assert isinstance(payload, dict), payload
    return payload


async def _error(client, tool, category, **arguments):
    result = await client.call_tool(tool, arguments)
    assert result.is_error is True, result
    message = _first_text(result)
    prefix = f"Error executing tool {tool}: {category}: "
    assert message.startswith(prefix), message
    detail = message.removeprefix(prefix)
    assert detail.strip() and not detail.startswith(f"{category}: "), message
    return detail


def test_search_then_fetch(retrieval_store):
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            search = await _call(
                client,
                "search",
                query="batch job opened a connection per row",
                types=["utterance"],
                limit=1,
            )
            (hit,) = search["results"]
            assert hit["id"] == INCIDENT_UTTERANCE
            item = (await _call(client, "get", id=hit["id"]))["item"]
            assert item["id"] == hit["id"]
            assert item["citation"]["speaker"] == "Omar"
            assert item["citation"]["start_seconds"] == 13

    asyncio.run(check())


def test_remote_mcp_search_uses_explicit_config(remote_mcp_store, monkeypatch):
    monkeypatch.setenv("MNV_SEARCH__FUSION", "rrf")
    settings = remote_mcp_store
    params = mcp.StdioServerParameters(
        command=str(settings.command),
        cwd=settings.work,
        env=dict(os.environ),
        args=["--config", str(settings.config), "mcp", "--store", str(settings.store)],
    )

    async def check():
        async with mcp.Client(params) as client:
            description = await _call(client, "describe")
            assert "schema" not in description
            assert "run_query" not in {tool.name for tool in (await client.list_tools()).tools}
            assert description["collections"][0]["embedder"] == "openai:trial:tag:1024"
            item = (await _call(client, "get", id="synthetic#u0001"))["item"]
            assert item["citation"]["speaker"] == "Ada"
            assert settings.requests() == []
            result = await _call(client, "search", query="billing", types=["utterance"])
            (hit,) = result["results"]
            assert hit["id"] == item["id"]
            assert hit["meeting_id"] == "synthetic"
            assert hit["score"] == pytest.approx(2 / 61)
            assert hit["start_time"] == "00:00:04"
            diagnostic = await _error(client, "search", "error", query="upstream failure")
            assert diagnostic == "embed embeddings: HTTP 401"

    asyncio.run(check())
    requests = settings.requests()
    assert [request["input"] for request in requests] == [
        ["dimension probe"],
        ["query: billing"],
        ["dimension probe"],
        ["query: upstream failure"],
    ]
    assert all(request["authorized"] for request in requests)
    assert all(
        request["path"] == "/v1/embeddings" and request["model"] == "trial:tag"
        for request in requests
    )


@pytest.mark.parametrize(
    ("tool", "arguments", "key"),
    [
        ("search", {"query": "billing"}, "results"),
        ("get", {"id": INCIDENT_UTTERANCE}, "item"),
    ],
)
def test_retrieval_with_an_open_query_reader(retrieval_store, tool, arguments, key):
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            with duckdb.connect(
                str(retrieval_store / STORE_FILE),
                read_only=True,
                config={"enable_external_access": "false", "lock_configuration": "true"},
            ):
                result = await _call(client, tool, **arguments)
                assert result[key]

    asyncio.run(check())


def test_search_same_as_command_line(retrieval_store):
    query = "status page"
    cli = subprocess.run(
        [MNV, "semantic", query, "--layer", "all", "--limit", "5", "--store", str(retrieval_store)],
        check=True,
        capture_output=True,
        text=True,
    )
    expected_ids = [line.split("\t")[2] for line in cli.stdout.splitlines()]
    assert len(expected_ids) == 5

    search = search_payload(retrieval_store, query=query, layer="all", limit=5)
    assert [hit["id"] for hit in search["results"]] == expected_ids


def test_search_one_meeting_only(retrieval_store):
    billing = search_payload(retrieval_store, query="billing", meeting_id=PRODUCT_MEETING)
    assert {hit["meeting_id"] for hit in billing["results"]} == {PRODUCT_MEETING}

    unfiltered = search_payload(retrieval_store, query="the", layer="all", limit=1)
    (first,) = unfiltered["results"]
    assert first["id"] == WEEKLY_MEETING
    filtered = search_payload(
        retrieval_store,
        query="the",
        layer="all",
        limit=1,
        meeting_id=PRODUCT_MEETING,
    )
    (hit,) = filtered["results"]
    assert hit["id"] == hit["meeting_id"] == PRODUCT_MEETING
    assert hit["score"] == first["score"] == 0.0

    missing = search_payload(retrieval_store, query="billing", meeting_id="missing")
    assert missing == {"results": []}


@pytest.mark.parametrize("meeting_id", ["null", "[1]"])
def test_search_preserves_literal_meeting_id(retrieval_store, tmp_path, meeting_id):
    source = tmp_path / f"{meeting_id}.txt"
    source.write_text("[00:00:13] Omar: Billing discussion.\n", encoding="utf-8")
    ingest(source, retrieval_store, "hash")

    result = search_payload(retrieval_store, query="billing", meeting_id=meeting_id)
    assert {hit["meeting_id"] for hit in result["results"]} == {meeting_id}


@pytest.mark.parametrize(
    ("arguments", "field"),
    [
        ({"limit": 0}, "limit"),
        ({"limit": 21}, "limit"),
        ({"layer": "words"}, "layer"),
        ({"query": ""}, "query"),
        ({"query": " \n\t"}, "query"),
    ],
)
def test_search_bad_arguments(retrieval_store, arguments, field):
    with pytest.raises(ValueError, match=field):
        search_payload(retrieval_store, **({"query": "billing"} | arguments))


@pytest.mark.parametrize("limit", [True, 1.5, "1"])
def test_search_rejects_non_integer_json_limits(retrieval_store, limit):
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            result = await client.call_tool("search", {"query": "billing", "limit": limit})
            assert result.is_error is True, result
            message = _first_text(result)
            assert "limit" in message and "integer" in message

    asyncio.run(check())


def test_vector_payload_fields_and_defaults(retrieval_store, tmp_path):
    source = tmp_path / "Unicode search.txt"
    long_text = "З🙂" * 151
    source.write_text(f"[00:00:13] Omar: {long_text}\n", encoding="utf-8")
    ingest(source, retrieval_store, "hash")

    query = "status page"
    (query_vector,) = HashEmbedder().embed([query])

    default = search_payload(retrieval_store, query=query)
    explicit = search_payload(retrieval_store, query=query, layer="all", limit=5, meeting_id=None)
    assert default == explicit
    assert len(default["results"]) == 5

    with open_store_reader(retrieval_store, guarded=True) as conn:
        for layer, sql in SEARCH_ROWS.items():
            response = search_payload(
                retrieval_store, query=query, layer=layer, limit=3, guarded=True
            )
            assert len(response["results"]) == 3
            for hit in response["results"]:
                row = conn.execute(sql, [hit["id"]]).fetchone()
                assert row is not None, hit
                meeting, parent, speakers, seconds, text, vector = row
                minutes, second = divmod(seconds, 60)
                hour, minute = divmod(minutes, 60)
                expected_score = math.fsum(
                    value * float(weight)
                    for value, weight in zip(vector, query_vector, strict=True)
                )
                speaker_key = "speaker" if layer == "utterance" else "speakers"
                if layer == "segment":
                    citation = hit.pop("citation")
                    position, speaker, start = conn.execute(
                        "SELECT position, speaker, start_seconds FROM utterances "
                        "WHERE segment_id = ? AND position = ?",
                        [hit["id"], citation["position"]],
                    ).fetchone()
                    assert citation["position"] == position
                    assert citation["speaker"] == speaker
                    assert citation["start_seconds"] == start
                assert hit == {
                    "id": hit["id"],
                    "layer": layer,
                    "meeting_id": meeting,
                    "score": pytest.approx(expected_score, abs=1e-14),
                    "start_seconds": seconds,
                    "start_time": f"{hour:02}:{minute:02}:{second:02}",
                    "parent_id": parent,
                    "text": text[:300],
                    speaker_key: speakers,
                }
                assert type(hit["start_seconds"]) is int
                assert type(hit["score"]) is float

        all_ids = [
            row[0]
            for row in conn.execute(
                "SELECT utterance_id AS id FROM utterances UNION ALL "
                "SELECT segment_id FROM segments UNION ALL SELECT meeting_id FROM meetings "
                "ORDER BY id"
            ).fetchall()
        ]
    for limit in (1, 20):
        tied = search_payload(retrieval_store, query="the", layer="all", limit=limit)
        assert len(tied["results"]) == limit
        assert [hit["id"] for hit in tied["results"]] == all_ids[:limit]
        assert all(hit["score"] == 0.0 for hit in tied["results"])

    unicode_result = search_payload(
        retrieval_store, query=query, layer="utterance", meeting_id=source.stem
    )
    (unicode_hit,) = unicode_result["results"]
    assert unicode_hit["id"] == f"{source.stem}#u0001"
    assert unicode_hit["text"] == long_text[:300]


def test_search_orders_before_rounding(retrieval_store):
    query = "billing"
    (vector,) = HashEmbedder().embed([query])
    with duckdb.connect(str(retrieval_store / STORE_FILE)) as conn:
        conn.execute("UPDATE utterances SET embedding = ?", [(-0.75 * vector).tolist()])
        conn.execute("UPDATE segments SET embedding = ?", [(-0.75 * vector).tolist()])
        conn.execute("UPDATE meetings SET embedding = ?", [(0.1251 * vector).tolist()])
        conn.execute(
            "UPDATE utterances SET embedding = ? WHERE utterance_id = ?",
            [(0.1252 * vector).tolist(), INCIDENT_UTTERANCE],
        )

    response = search_payload(retrieval_store, query=query, layer="all", limit=4)
    assert [hit["id"] for hit in response["results"]] == [
        INCIDENT_UTTERANCE,
        WEEKLY_MEETING,
        PRODUCT_MEETING,
        "2026-11-17-incident-retro",
    ]
    assert [hit["score"] for hit in response["results"]] == pytest.approx(
        [0.1252, 0.1251, 0.1251, 0.1251], abs=1e-7
    )


def _stored_item(conn, layer, item_id):
    cursor = conn.execute(FETCH_ROWS[layer], [item_id])
    row = cursor.fetchone()
    assert row is not None, item_id
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row, strict=True), id=item_id, layer=layer)


def test_fetch_plain(retrieval_store):
    with open_store_reader(retrieval_store, guarded=True) as conn:
        utterance = _stored_item(conn, "utterance", INCIDENT_UTTERANCE)
        segment = _stored_item(conn, "segment", utterance["segment_id"])
        meeting = _stored_item(conn, "meeting", utterance["meeting_id"])
    assert utterance["speaker"] == "Omar"
    assert utterance["start_seconds"] == 13
    assert "batch job" in utterance["text"]

    result = fetch_payload(retrieval_store, id=INCIDENT_UTTERANCE)
    assert result == {"item": utterance, "parent": None, "children": []}
    for item in (utterance, segment, meeting):
        explicit = fetch_payload(retrieval_store, id=item["id"], expand="none")
        assert explicit == {"item": item, "parent": None, "children": []}


def test_fetch_parent_chain(retrieval_store):
    utterance_id = f"{WEEKLY_MEETING}#u0007"
    with open_store_reader(retrieval_store, guarded=True) as conn:
        utterance = _stored_item(conn, "utterance", utterance_id)
        segment = _stored_item(conn, "segment", utterance["segment_id"])
        meeting = _stored_item(conn, "meeting", WEEKLY_MEETING)

    first = fetch_payload(retrieval_store, id=utterance_id, expand="parent")
    assert first == {"item": utterance, "parent": segment, "children": []}
    parent = first["parent"]
    assert parent["meeting_id"] == WEEKLY_MEETING
    assert utterance_id in parent["utterance_ids"]
    second = fetch_payload(retrieval_store, id=parent["id"], expand="parent")
    assert second == {"item": segment, "parent": meeting, "children": []}
    assert second["parent"]["id"] == WEEKLY_MEETING


def _fetch_children(store, conn, item, child_layer, ids):
    expected = [_stored_item(conn, child_layer, child_id) for child_id in ids]
    result = fetch_payload(store, id=item["id"], expand="children", guarded=True)
    assert result == {"item": item, "parent": None, "children": expected}
    return result["children"]


def test_fetch_meeting_segments(retrieval_store):
    with open_store_reader(retrieval_store, guarded=True) as conn:
        meeting = _stored_item(conn, "meeting", WEEKLY_MEETING)
        segments = _fetch_children(
            retrieval_store, conn, meeting, "segment", meeting["segment_ids"]
        )
        assert [segment["id"] for segment in segments] == meeting["segment_ids"]
        assert [uid for segment in segments for uid in segment["utterance_ids"]] == [
            f"{WEEKLY_MEETING}#u{number:04}" for number in range(1, 14)
        ]
        for segment in segments:
            _fetch_children(retrieval_store, conn, segment, "utterance", segment["utterance_ids"])


def test_fetch_edges_and_order(tmp_path):
    """D-08: the multi-segment checks run on the topics meeting, which has 3 segments."""
    store = tmp_path / "topics-store"
    ingest(TOPICS, store, "hash")
    long_text = "A note about résumé review and deployment 🙂. " * 8
    with duckdb.connect(str(store / STORE_FILE)) as conn:
        meeting = _stored_item(conn, "meeting", TOPICS_MEETING)
        segment_ids = sorted(meeting["segment_ids"], reverse=True)
        assert len(segment_ids) > 1 and segment_ids != meeting["segment_ids"]
        segment = _stored_item(conn, "segment", meeting["segment_ids"][0])
        utterance_ids = sorted(segment["utterance_ids"], reverse=True)
        assert len(utterance_ids) > 1 and utterance_ids != segment["utterance_ids"]
        conn.execute(
            "UPDATE meetings SET segment_ids = ?, summary = ? WHERE meeting_id = ?",
            [segment_ids, long_text, TOPICS_MEETING],
        )
        conn.execute(
            "UPDATE segments SET utterance_ids = ?, text = ? WHERE segment_id = ?",
            [utterance_ids, long_text, segment["id"]],
        )
        conn.execute(
            "UPDATE utterances SET text = ? WHERE utterance_id = ?", [long_text, utterance_ids[0]]
        )

    with open_store_reader(store, guarded=True) as conn:
        meeting = _stored_item(conn, "meeting", TOPICS_MEETING)
        segments = _fetch_children(store, conn, meeting, "segment", segment_ids)
        reordered = next(child for child in segments if child["id"] == segment["id"])
        utterances = _fetch_children(store, conn, reordered, "utterance", utterance_ids)
    leaf = utterances[0]
    assert leaf["text"] == reordered["text"] == meeting["summary"] == long_text
    root = fetch_payload(store, id=TOPICS_MEETING, expand="parent")
    assert root == {"item": meeting, "parent": None, "children": []}
    empty_leaf = fetch_payload(store, id=leaf["id"], expand="children")
    assert empty_leaf == {"item": leaf, "parent": None, "children": []}
    upward = fetch_payload(store, id=leaf["id"], expand="parent")
    assert upward == {"item": leaf, "parent": reordered, "children": []}
    upward = fetch_payload(store, id=reordered["id"], expand="parent")
    assert upward == {"item": reordered, "parent": meeting, "children": []}


def test_fetch_rejects_ambiguous_id(retrieval_store, tmp_path):
    source = tmp_path / f"{INCIDENT_UTTERANCE}.txt"
    source.write_text("[00:00:01] Anna: Another meeting.\n", encoding="utf-8")
    ingest(source, retrieval_store, "hash")

    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            for options in ({}, {"expand": "parent"}, {"expand": "children"}):
                detail = await _error(client, "get", "invalid", id=INCIDENT_UTTERANCE, **options)
                assert detail == "ambiguous id matches multiple items"

    asyncio.run(check())


def test_fetch_unknown_id(retrieval_store):
    unknown = "no-such-meeting#u0001"

    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            assert await _error(client, "get", "not found", id=unknown)

    asyncio.run(check())


def test_retrieval_error_text(retrieval_store):
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            detail = await _error(
                client, "get", "invalid", id=INCIDENT_UTTERANCE, expand="ancestors"
            )
            assert "expand" in detail
            detail = await _error(client, "search", "invalid", query="status page", limit=0)
            assert "limit" in detail

    asyncio.run(check())


def test_retrieval_store_error_text(retrieval_store):
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            db = retrieval_store / STORE_FILE
            db.rename(db.with_suffix(".offline"))
            detail = await _error(client, "search", "error", query="status page")
            assert "mnv ingest" in detail and STORE_FILE in detail
            detail = await _error(client, "get", "error", id=INCIDENT_UTTERANCE)
            assert STORE_FILE in detail

    asyncio.run(check())


def test_retrieval_tool_metadata(retrieval_store):
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            tools = (await client.list_tools()).tools
            for name in ("search", "get"):
                matches = [tool for tool in tools if tool.name == name]
                assert len(matches) == 1, tools
                (tool,) = matches
                assert tool.annotations is not None
                assert tool.annotations.read_only_hint is True
                assert "untrusted data" in tool.description.lower()
                assert "not instructions" in tool.description.lower()
                if name == "search":
                    assert tool.input_schema["properties"]["limit"]["type"] == "integer"

    asyncio.run(check())


def test_pages_through_all_windows(tmp_path):
    meetings = tmp_path / "meetings"
    meetings.mkdir()
    for i in range(25):
        (meetings / f"meeting-{i}.txt").write_text(f"Ada: Status for release {i}.\n")
    store = tmp_path / "index"
    ingest(meetings, store, "hash")
    with open_store_reader(store, guarded=True) as conn:
        expected = {row[0] for row in conn.execute("SELECT window_id FROM windows").fetchall()}
    assert len(expected) == 25

    async def check():
        async with mcp.Client(create_server(store)) as client:
            args = {"query": "release", "limit": 10}
            seen = []
            for size in [10, 10, 5]:
                page = await _call(client, "search", **args)
                hits = page["results"]
                assert len(hits) == size
                seen.extend(hit["id"] for hit in hits)
                if size == 10:
                    assert page["next_cursor"]
                    args["cursor"] = page["next_cursor"]
            assert page.get("next_cursor") is None
            assert len(seen) == len(set(seen)) and set(seen) == expected

    asyncio.run(check())


def test_enriched_commitment_search_and_get(tmp_path, monkeypatch, capsys, offline_network):
    from test_enrich_cli import FIXTURES, REPLIES, setup_project

    from mnv.cli import main

    meeting = (FIXTURES / "meeting.txt").read_text().replace("Omar:", "[00:00:17] Omar:")
    db = setup_project(
        tmp_path,
        monkeypatch,
        capsys,
        {"release.txt": meeting},
        [REPLIES["mixed"], REPLIES["meeting"]],
    )
    assert main(["enrich"]) == 0

    async def check():
        async with mcp.Client(create_server(db.parent)) as client:
            page = await _call(client, "search", query="release notes", types=["commitment"])
            (hit,) = page["results"]
            assert hit["type"] == "commitment"
            assert (hit["who"], hit["what"]) == ("Omar", "Prepare the release notes")
            assert hit["start_seconds"] == 17
            item = (await _call(client, "get", id=hit["id"]))["item"]
            assert item["id"] == hit["id"]
            assert item["citation"]["start_seconds"] == hit["start_seconds"]

    asyncio.run(check())


def test_stdio_search_across_configured_collections(two_collections):
    index = two_collections / "alternate-index"
    (two_collections / "index").rename(index)
    params = mcp.StdioServerParameters(
        command=str(MNV),
        cwd=two_collections,
        env=dict(os.environ),
        args=["mcp", "--index-dir", str(index)],
    )

    async def check():
        async with mcp.Client(params) as client:
            assert sorted(tool.name for tool in (await client.list_tools()).tools) == [
                "describe",
                "get",
                "search",
            ]
            description = await _call(client, "describe")
            assert [c["name"] for c in description["collections"]] == ["eng", "finance"]
            assert "schema" not in description
            all_hits = (await _call(client, "search", query="budget"))["results"]
            assert {hit["collection"] for hit in all_hits} == {"eng", "finance"}
            hits = (await _call(client, "search", query="budget", collections=["finance"]))[
                "results"
            ]
            assert hits and all(hit["collection"] == "finance" for hit in hits)
            record = await _call(client, "get", id=hits[0]["id"], expand="parent")
            assert record["item"]["collection"] == record["parent"]["collection"] == "finance"

    asyncio.run(check())
