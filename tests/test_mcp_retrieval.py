import asyncio
import json

import mcp
import pytest
from mcp.types import TextContent

from mnv.mcp_server import create_server
from mnv.store import ingest

INCIDENT_UTTERANCE = "2026-11-17-incident-retro#u0002"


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


def test_fetch_rejects_ambiguous_id(retrieval_store, tmp_path):
    source = tmp_path / f"{INCIDENT_UTTERANCE}.txt"
    source.write_text("[00:00:01] Anna: Another meeting.\n", encoding="utf-8")
    ingest(source, retrieval_store, "hash")

    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            for options in ({}, {"expand": "parent"}, {"expand": "children"}):
                result = await client.call_tool("fetch", {"id": INCIDENT_UTTERANCE, **options})
                assert result.is_error is True
                detail = _first_text(result)
                assert detail.startswith("Error executing tool fetch: invalid: ")
                assert "ambiguous" in detail and INCIDENT_UTTERANCE in detail

    asyncio.run(check())


@pytest.mark.parametrize("meeting_id", ["null", "[1]"])
def test_search_preserves_literal_meeting_id(retrieval_store, tmp_path, meeting_id):
    source = tmp_path / f"{meeting_id}.txt"
    source.write_text("[00:00:13] Omar: Billing discussion.\n", encoding="utf-8")
    ingest(source, retrieval_store, "hash")

    async def check():
        async with mcp.Client(create_server(retrieval_store)) as client:
            result = await _call(client, "semantic_search", query="billing", meeting_id=meeting_id)
            assert {hit["meeting_id"] for hit in result["results"]} == {meeting_id}

    asyncio.run(check())
