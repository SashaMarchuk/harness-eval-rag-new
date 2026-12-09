import asyncio
import json

import mcp
from mcp.types import TextContent

from mnv.mcp_server import create_server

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
