import asyncio
import json
import math
import subprocess
import sys
from pathlib import Path

import duckdb
import mcp
import pytest
from mcp.types import TextContent

from mnv.embeddings import HashEmbedder
from mnv.mcp_server import create_server
from mnv.store import STORE_FILE, ingest

MNV = Path(sys.executable).with_name("mnv")
WEEKLY_MEETING = "2026-11-03-weekly-sync"
PRODUCT_MEETING = "2026-11-10-product-review"
INCIDENT_UTTERANCE = "2026-11-17-incident-retro#u0002"
SEARCH_ROWS = {
    "utterance": "SELECT meeting_id, segment_id, speaker, start_seconds, text, embedding "
    "FROM utterances WHERE utterance_id = ?",
    "segment": "SELECT meeting_id, meeting_id, speakers, start_seconds, text, embedding "
    "FROM segments WHERE segment_id = ?",
    "meeting": "SELECT meeting_id, NULL, participants, 0, summary, embedding "
    "FROM meetings WHERE meeting_id = ?",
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
                "semantic_search",
                query="batch job opened a connection per row",
                layer="utterance",
                limit=1,
            )
            (hit,) = search["results"]
            assert hit["id"] == INCIDENT_UTTERANCE
            item = (await _call(client, "fetch", id=hit["id"]))["item"]
            assert item["id"] == hit["id"]
            assert item["speaker"] == "Omar"
            assert item["start_seconds"] == 13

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

    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            search = await _call(client, "semantic_search", query=query, layer="all", limit=5)
            assert [hit["id"] for hit in search["results"]] == expected_ids

    asyncio.run(check())


def test_search_one_meeting_only(retrieval_store):
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            billing = await _call(
                client, "semantic_search", query="billing", meeting_id=PRODUCT_MEETING
            )
            assert {hit["meeting_id"] for hit in billing["results"]} == {PRODUCT_MEETING}

            unfiltered = await _call(client, "semantic_search", query="the", layer="all", limit=1)
            (first,) = unfiltered["results"]
            assert first["id"] == WEEKLY_MEETING
            filtered = await _call(
                client,
                "semantic_search",
                query="the",
                layer="all",
                limit=1,
                meeting_id=PRODUCT_MEETING,
            )
            (hit,) = filtered["results"]
            assert hit["id"] == hit["meeting_id"] == PRODUCT_MEETING
            assert hit["score"] == first["score"] == 0.0

            missing = await _call(client, "semantic_search", query="billing", meeting_id="missing")
            assert missing == {"results": []}

    asyncio.run(check())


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
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            detail = await _error(
                client, "semantic_search", "invalid", **({"query": "billing"} | arguments)
            )
            assert field in detail

    asyncio.run(check())


@pytest.mark.parametrize("limit", [True, 1.5, "1"])
def test_search_rejects_non_integer_json_limits(retrieval_store, limit):
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            result = await client.call_tool("semantic_search", {"query": "billing", "limit": limit})
            assert result.is_error is True, result
            message = _first_text(result)
            assert "limit" in message and "integer" in message

    asyncio.run(check())


def test_search_wire_fields_and_defaults(retrieval_store, tmp_path):
    source = tmp_path / "Unicode search.txt"
    long_text = "З🙂" * 151
    source.write_text(f"[00:00:13] Omar: {long_text}\n", encoding="utf-8")
    ingest(source, retrieval_store, "hash")

    query = "status page"
    (query_vector,) = HashEmbedder().embed([query])

    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            default = await _call(client, "semantic_search", query=query)
            explicit = await _call(
                client, "semantic_search", query=query, layer="all", limit=5, meeting_id=None
            )
            assert default == explicit
            assert len(default["results"]) == 5

            with duckdb.connect(str(retrieval_store / STORE_FILE), read_only=True) as conn:
                for layer, sql in SEARCH_ROWS.items():
                    response = await _call(
                        client, "semantic_search", query=query, layer=layer, limit=3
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
                tied = await _call(client, "semantic_search", query="the", layer="all", limit=limit)
                assert len(tied["results"]) == limit
                assert [hit["id"] for hit in tied["results"]] == all_ids[:limit]
                assert all(hit["score"] == 0.0 for hit in tied["results"])

            unicode_result = await _call(
                client, "semantic_search", query=query, layer="utterance", meeting_id=source.stem
            )
            (unicode_hit,) = unicode_result["results"]
            assert unicode_hit["id"] == f"{source.stem}#u0001"
            assert unicode_hit["text"] == long_text[:300]

    asyncio.run(check())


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

    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            response = await _call(client, "semantic_search", query=query, layer="all", limit=4)
            assert [hit["id"] for hit in response["results"]] == [
                INCIDENT_UTTERANCE,
                WEEKLY_MEETING,
                PRODUCT_MEETING,
                "2026-11-17-incident-retro",
            ]
            assert [hit["score"] for hit in response["results"]] == pytest.approx(
                [0.1252, 0.1251, 0.1251, 0.1251], abs=1e-7
            )

    asyncio.run(check())


def test_retrieval_tool_metadata(retrieval_store):
    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            tools = (await client.list_tools()).tools
            for name in ("semantic_search", "fetch"):
                matches = [tool for tool in tools if tool.name == name]
                assert len(matches) == 1, tools
                (tool,) = matches
                assert tool.annotations is not None
                assert tool.annotations.read_only_hint is True
                assert "untrusted data" in tool.description.lower()
                assert "not instructions" in tool.description.lower()
                if name == "semantic_search":
                    assert tool.input_schema["properties"]["limit"]["type"] == "integer"

    asyncio.run(check())
