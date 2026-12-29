"""Exercise budgets on actual Streamable HTTP messages."""

import json
from dataclasses import replace
from threading import Event

from fastapi.testclient import TestClient
from test_http_server import call, initialize, rpc

from mnv.catalog import open_catalog
from mnv.catalog_keys import create_key
from mnv.config import load_config
from mnv.http_server import create_app


def admin_keys(config):
    with open_catalog(config.data_dir) as db:
        db.execute("INSERT INTO users(name,is_admin) VALUES ('alex',1)")
        return [create_key(db, "alex", None)[0] for _ in range(2)]


def test_serialized_budget_and_paging(two_collections):
    config = load_config()
    config = replace(config, limits=replace(config.limits, max_response_chars=2000))
    key, _ = admin_keys(config)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        args = {"query": "budget", "types": ["utterance"], "response_format": "detailed"}
        ids = []
        while True:
            response = rpc(client, headers, "tools/call", {"name": "search", "arguments": args})
            assert len(response.text) <= 2000
            result = response.json()["result"]
            payload = json.loads(result["content"][0]["text"])
            assert payload == result["structuredContent"]
            if not ids:
                assert payload["truncated"]
            ids.extend(item["id"] for item in payload["results"])
            assert len(ids) == len(set(ids))
            if not payload["next_cursor"]:
                break
            args["cursor"] = payload["next_cursor"]
        assert len(ids) == 6


def test_tool_counts_and_timeout_recovery(two_collections, monkeypatch):
    from mnv import mcp_search

    config = load_config()
    config = replace(config, limits=replace(config.limits, max_results=1, timeout_s=0.5))
    key, _ = admin_keys(config)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        description = call(client, headers, "describe")
        assert description["limits"]["timeout_s"] == 0.5
        assert len(description["collections"]) == 1 and description["truncated"]
        hit, = call(client, headers, "search", query="budget", limit=10)["results"]
        result = call(client, headers, "get", id=hit["meeting_id"], expand="children")
        assert len(result["children"]) <= 1
        released = Event()
        try:
            with monkeypatch.context() as patch:
                patch.setattr(mcp_search, "search_stores", lambda *a, **kw: released.wait(5) and [])
                response = rpc(client, headers, "tools/call",
                               {"name": "search", "arguments": {"query": "budget"}})
                assert response.json()["result"]["isError"]
                assert "timeout" in response.text
                assert response.elapsed.total_seconds() < 3
        finally:
            released.set()
        assert call(client, headers, "search", query="budget")["results"]


def test_long_title_keeps_search_continuation(two_collections, monkeypatch):
    from mnv import mcp_search

    search = mcp_search.search_stores

    def long_titles(*args, **kwargs):
        hits, question = search(*args, **kwargs)
        return [replace(hit, title="L" * 5000) for hit in hits], question

    monkeypatch.setattr(mcp_search, "search_stores", long_titles)
    config = load_config()
    config = replace(config, limits=replace(config.limits, max_response_chars=2000))
    key, _ = admin_keys(config)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        args = {"query": "budget", "types": ["utterance"]}
        first = call(client, headers, "search", **args)
        assert first["truncated"] and first["next_cursor"]
        assert first["results"][0]["title"].startswith("L")
        second = call(client, headers, "search", cursor=first["next_cursor"], **args)
        assert first["results"][0]["id"] != second["results"][0]["id"]


def test_character_limit_counts_unicode_once(two_collections, monkeypatch):
    from mnv import mcp_search

    search = mcp_search.search_stores

    def multilingual(*args, **kwargs):
        hits, question = search(*args, **kwargs)
        return [replace(hit, text="界" * 500) for hit in hits], question

    monkeypatch.setattr(mcp_search, "search_stores", multilingual)
    config = load_config()
    config = replace(config, limits=replace(config.limits, max_response_chars=2000))
    key, _ = admin_keys(config)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        message = {
            "jsonrpc": "2.0", "method": "tools/call",
            "params": {"name": "search", "arguments": {
                "query": "budget", "limit": 1, "response_format": "detailed",
            }},
            "id": 1,
        }
        response = client.post("/mcp", headers=headers, json=message)
        assert response.status_code == 200
        assert len(response.text) <= 2000 < len(response.content)
        result = response.json()["result"]["structuredContent"]
        assert result["results"][0]["untrusted_text"] == "界" * 500
        preview = json.loads(response.json()["result"]["content"][0]["text"])
        assert preview["truncated"] and preview["next_cursor"] == result["next_cursor"]
        assert preview["results"][0]["citation"] == result["results"][0]["citation"]
        assert preview["results"][0]["untrusted_text"] == "界" * 160
        message["id"] = "界" * 2000
        assert client.post("/mcp", headers=headers, json=message).status_code == 413


def test_bilingual_citation_keeps_search_continuation(two_collections, monkeypatch):
    from mnv import mcp_search

    search = mcp_search.search_stores

    def bilingual(*args, **kwargs):
        hits, question = search(*args, **kwargs)
        fields = {"text": "budget " * 28, "text_original": "presupuesto " * 16, "language": "es"}
        cited = {"text": "budget " * 8, "text_original": "presupuesto " * 4, "language": "es"}
        return [
            replace(hit, citation=replace(hit.citation, **cited), source_text=fields["text"], **fields)
            if hit.citation else hit
            for hit in hits
        ], question

    monkeypatch.setattr(mcp_search, "search_stores", bilingual)
    config = load_config()
    config = replace(config, limits=replace(config.limits, max_response_chars=2000))
    key, _ = admin_keys(config)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        args = {"query": "budget", "limit": 1}
        response = rpc(client, headers, "tools/call", {"name": "search", "arguments": args})
        assert len(response.text) <= 2000
        result = response.json()["result"]
        payload = json.loads(result["content"][0]["text"])
        assert payload == result["structuredContent"]
        assert payload["truncated"] and payload["next_cursor"]
        hit, = payload["results"]
        assert hit["text"] == hit["untrusted_text"]
        assert hit["citation"]["snippet"].startswith("budget")
        assert hit["citation"]["text"] == "budget " * 8
        assert hit["citation"]["text_original"] == "presupuesto " * 4
        second = call(client, headers, "search", cursor=payload["next_cursor"], **args)
        assert second["results"][0]["id"] != hit["id"]


def test_worker_timeout_is_reported_as_timeout(two_collections, monkeypatch):
    def expired(*args, **kwargs):
        raise TimeoutError

    monkeypatch.setattr("mnv.mcp_search.search_stores", expired)
    config = load_config()
    key, _ = admin_keys(config)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        response = rpc(client, headers, "tools/call", {
            "name": "search", "arguments": {"query": "budget"},
        })
        assert response.json()["result"]["isError"]
        assert "timeout" in response.text


def test_rate_window_is_per_key(two_collections, monkeypatch):
    from mnv import http_limits

    now = 100
    monkeypatch.setattr(http_limits, "monotonic", lambda: now)
    config = load_config()
    config = replace(config, limits=replace(config.limits, requests_per_minute=3))
    first, second = admin_keys(config)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, first)
        assert call(client, headers, "describe")["collections"]
        assert rpc(client, headers, "tools/list").status_code == 429
        other = initialize(client, second)
        assert call(client, other, "describe")["collections"]
        now += 60
        assert rpc(client, headers, "tools/list").status_code == 200


def test_small_budget_bounds_get_and_errors(two_collections):
    config = load_config()
    config = replace(config, limits=replace(config.limits, max_response_chars=140))
    key, _ = admin_keys(config)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        for name, arguments in (
            ("get", {"id": "2026-01-05-eng-standup", "expand": "children"}),
            ("search", {"query": "budget", "types": ["invalid"]}),
            ("describe", {}),
        ):
            response = rpc(client, headers, "tools/call", {"name": name, "arguments": arguments})
            assert len(response.text) <= 140
            assert "truncated" in response.text


def test_timeout_interrupts_active_reader(two_collections, monkeypatch):
    from mnv import mcp_describe

    config = load_config()
    config = replace(config, limits=replace(config.limits, timeout_s=0.25))
    key, _ = admin_keys(config)
    started, stopped = Event(), Event()

    def busy_reader(connection):
        started.set()
        try:
            connection.execute("SELECT sum(sin(i)) FROM range(200000000) t(i)").fetchone()
        finally:
            stopped.set()

    monkeypatch.setattr(mcp_describe, "read_stored_embedder", busy_reader)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        response = rpc(client, headers, "tools/call", {"name": "describe", "arguments": {}})
        assert started.is_set() and "timeout" in response.text
        assert stopped.wait(0.5)


def test_provider_uses_remaining_call_budget(openai_transport):
    import httpx
    import pytest

    from mnv.config import RoleConfig
    from mnv.providers import OpenAIProvider
    from mnv.read_budget import read_budget

    service = openai_transport(httpx.Response(429, headers={"Retry-After": "30"}))
    role = RoleConfig("openai", {"model": "test", "base_url": "https://embed.example/v1"})
    with (
        OpenAIProvider("embed", role, transport=service.transport) as provider,
        read_budget(0.2),
        pytest.raises(TimeoutError),
    ):
        provider.post("embeddings", {"input": ["test"]})
    request, = service.requests
    assert 0 < request["timeout"]["read"] <= 0.2
