"""Offline MCP checks for TRN-004 and TRN-008."""

import asyncio
import json
from pathlib import Path

import mcp
import pytest
from mcp.server.mcpserver import MCPServer
from test_bilingual_results import QUERY, QUESTION, SECOND, SOURCE
from test_bilingual_results import bilingual as store_fixture

from mnv import translation
from mnv.cli import main
from mnv.config import load_config
from mnv.embeddings import HashEmbedder
from mnv.find import store_ref
from mnv.mcp_fetch import fetch_payload
from mnv.mcp_search import register_search, search_payload
from mnv.mcp_server import create_server

__all__ = ["store_fixture"]


def call(server, tool="search", **kwargs):
    async def run():
        async with mcp.Client(server) as client:
            result = await client.call_tool(tool, kwargs)
            assert not result.is_error, result
            return json.loads(result.content[0].text)

    return asyncio.run(run())


def test_query_length(store_fixture):
    server = create_server(store_fixture, config=load_config())
    query = "a" * 4000
    assert call(server, query=query)["question"] == query

    async def reject():
        async with mcp.Client(server) as client:
            result = await client.call_tool("search", {"query": query + "a"})
            assert result.is_error
            assert "invalid: query must contain at most 4,000 characters" in result.content[0].text

    asyncio.run(reject())


@pytest.mark.parametrize("style", ["concise", "detailed"])
def test_mcp_hit(store_fixture, style):
    server = create_server(store_fixture, config=load_config())
    output = call(server, query=QUESTION, types=["utterance"], response_format=style)
    assert output["question_original"] == QUESTION
    assert output["question"] == QUERY
    hit = output["results"][0]
    assert hit["text"] == "The meeting will be on Monday morning"
    assert hit["text_original"] == "La reunión será el lunes por la mañana"
    assert hit["language"] == "es"
    got = call(server, "get", id=hit["id"], expand="parent")
    assert got["item"]["text_original"] == SOURCE
    assert got["item"]["language"] == "es"
    assert got["parent"]["language"] == "mixed"
    assert got["parent"]["text_original"] == f"{SOURCE}\n{SECOND}"
    neighbours = call(server, "get", id=hit["id"], expand="neighbours")["neighbours"]
    assert neighbours[0]["text"] == neighbours[0]["text_original"] == SECOND


def test_alternate_serializers(store_fixture):
    output = search_payload(store_fixture, QUESTION, "utterance", config=load_config())
    assert output["question"] == QUERY
    hit = output["results"][0]
    assert hit["text_original"] == SOURCE
    assert hit["language"] == "es"
    got = fetch_payload(store_fixture, hit["id"], "parent")
    assert got["parent"]["language"] == "mixed"


def test_default_local_search(store_fixture):
    payload = call(create_server(store_fixture), query=QUESTION)
    assert payload["question"] == QUERY
    assert payload["results"][0]["language"] == "mixed"
    assert search_payload(store_fixture, QUESTION)["question"] == QUERY


@pytest.mark.parametrize("error", [RuntimeError, ImportError])
def test_fallback(store_fixture, monkeypatch, error):
    def fail(*args):
        raise error("private provider diagnostic")

    monkeypatch.setattr(translation, "translate", fail)
    output = call(create_server(store_fixture, config=load_config()), query=QUESTION)
    assert output["translation_status"] == "not translated"
    assert output["question"] == QUESTION
    assert output["results"]
    assert "private provider" not in str(output)


@pytest.mark.parametrize("mode", ["english", "multilingual"])
def test_mcp_unset_mode(store_fixture, mode):
    if mode == "multilingual":
        Path("mnv.yaml").write_text("language: {mode: multilingual}\n")
        assert main(["ingest", "team.srt", "--store", "raw", "--embedder", "hash"]) == 0
        store_fixture = Path("raw")
    Path("mnv.yaml").write_text("{}")
    output = call(create_server(store_fixture, config=load_config()), query=QUESTION)
    if mode == "english":
        assert output["question"] == QUERY
    else:
        assert "question" not in output
        assert output["results"]


def test_scope(store_fixture, monkeypatch):
    Path("mnv.yaml").write_text("language: {mode: multilingual}\n")
    assert main(["ingest", "team.srt", "--store", "other", "--embedder", "hash"]) == 0
    Path("mnv.yaml").write_text("language: {mode: english}\n")
    server = MCPServer("mnv")
    register_search(server, [store_ref(store_fixture), store_ref(Path("other"))], load_config())
    inputs = []
    embed = HashEmbedder.embed_query
    monkeypatch.setattr(HashEmbedder, "embed_query", lambda self, text: inputs.append(text) or embed(self, text))
    assert call(server, query=QUESTION, collections=[])["results"] == []
    assert not inputs
    output = call(server, query=QUESTION, collections=["index"])
    assert inputs == [QUERY]
    assert "other" not in str(output)
    inputs.clear()
    mixed = MCPServer("mnv")
    Path("mnv.yaml").write_text("models: {embed: {type: hash}}\n")
    register_search(mixed, [store_ref(store_fixture), store_ref(Path("other"))], load_config())
    output = call(mixed, query=QUESTION)
    assert inputs == [QUERY, QUESTION]
    assert {hit["collection"] for hit in output["results"]} == {"index", "other"}
    inputs.clear()

    async def mismatch(params):
        async with mcp.Client(server) as client:
            return await client.call_tool("search", params)

    for params in ({"query": QUESTION, "collections": ["other"]}, {"query": QUESTION}):
        error = asyncio.run(mismatch(params))
        assert error.is_error
        message = error.content[0].text
        assert all(word in message for word in ("english", "multilingual", "mnv rebuild --store <store>"))
    assert not inputs


def test_excluded_store_does_not_influence_language(store_fixture, monkeypatch):
    from types import SimpleNamespace

    Path("other.srt").write_text("1\n00:00:01,000 --> 00:00:05,000\nBen: Billing\n")
    monkeypatch.setattr(translation, "meeting_languages", lambda texts: ["en"])
    assert main(["ingest", "other.srt", "--store", "other", "--embedder", "hash"]) == 0
    config = load_config()
    server = MCPServer("mnv")
    register_search(server, [store_ref(store_fixture), store_ref(Path("other"))], config)
    monkeypatch.setattr(translation, "_detector", lambda: SimpleNamespace(
        rank=lambda text: [("es", 0.39), ("en", 0.31)],
        classify=lambda text: ("es", 0.39),
    ))
    output = call(server, query=QUESTION, collections=["other"])
    assert output["question_language"] == "en"
    assert output["question"] == QUESTION
    assert "team" not in str(output)
    assert call(server, query=QUESTION)["question"] == QUERY
