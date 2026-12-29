"""Verify the audit file at the HTTP boundary, including SDK error responses."""

import json
import logging
from dataclasses import replace
from datetime import datetime
from threading import Event

import pytest
from fastapi.testclient import TestClient
from test_http_server import call, initialize, rpc

from mnv.catalog import open_catalog
from mnv.catalog_keys import revoke_key
from mnv.cli import main
from mnv.config import load_config
from mnv.http_server import create_app


@pytest.fixture
def key(access_collections, capsys):
    assert main(["users", "add", "alex", "--admin"]) == 0
    assert main(["keys", "create", "--user", "alex"]) == 0
    return capsys.readouterr().out.strip()


def _records(config):
    path = config.data_dir / "audit.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.mark.parametrize("log_queries", [False, True])
def test_audit_metadata_and_text_policy(key, caplog, log_queries):
    caplog.set_level(logging.INFO)
    config = load_config()
    config = replace(config, audit=replace(config.audit, log_queries=log_queries))
    before = _records(config)
    query = "budget ConfidentialSearch"
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        assert call(client, headers, "search", query="budget", collections=[])["results"] == []
        result = call(client, headers, "search", query=query, collections=["finance"], limit=1)
        assert "Travel costs" in result["results"][0]["untrusted_text"]
        assert rpc(client, headers, "tools/call", {
            "name": "unknown", "arguments": {"query": "private argument"},
        }).json()["result"]["isError"]
        assert rpc(client, headers, "tools/call", {
            "name": "search", "arguments": {"query": f"Bearer {key}", "types": ["invalid"]},
        }).json()["result"]["isError"]
        assert client.delete("/mcp", headers=headers).status_code == 200

    records = _records(config)
    assert records[:len(before)] == before
    events = records[len(before):]
    assert [event["outcome"] for event in events] == ["ok", "ok", "ok", "ok", "error", "error", "ok"]
    assert len({event["request_id"] for event in events}) == len(events)
    for event in events:
        assert datetime.fromisoformat(event["time"]).tzinfo is not None
        assert event["user"] == "alex"
        assert event["key_hint"] == "mnv_…" + key[-4:]
        assert event["endpoint"] == "/mcp"
        assert event["latency_ms"] >= 0
    assert events[2]["effective_collections"] == []
    assert events[2]["result_count"] == 0
    search = events[3]
    assert search["tool"] == "search"
    assert search["requested_collections"] == search["effective_collections"] == ["finance"]
    assert search["result_count"] == 1
    assert events[4]["result_count"] == 0
    assert search.get("query") == (query if log_queries else None)
    audit_text = json.dumps(events)
    assert key not in audit_text + caplog.text
    assert "Travel costs" not in audit_text + caplog.text
    assert query not in caplog.text
    if log_queries:
        assert events[5]["query"] == "Bearer [redacted]"
    if not log_queries:
        assert "ConfidentialSearch" not in audit_text
        assert "private argument" not in audit_text


@pytest.mark.parametrize("log_queries", [False, True])
def test_ask_audit(key, log_queries):
    config = load_config()
    config = replace(config, audit=replace(config.audit, log_queries=log_queries))
    headers = {"Authorization": f"Bearer {key}"}
    question = f"Private question {key}"
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        response = client.post("/api/ask", headers=headers, json={
            "question": question, "collections": ["missing"],
        })
        assert response.status_code == 200
        assert client.post("/api/ask", json={"question": question}).status_code == 401
    event, denial = _records(config)[-2:]
    assert event["endpoint"] == denial["endpoint"] == "/api/ask"
    assert event["requested_collections"] == ["missing"]
    assert event["effective_collections"] == []
    assert event["result_count"] == 0 and event["outcome"] == "ok"
    assert denial["outcome"] == "denied" and "query" not in denial
    assert event.get("query") == ("Private question [redacted]" if log_queries else None)
    assert key not in json.dumps([event, denial])


def test_encoded_collection_filter_is_audited_after_validation(key):
    config = load_config()
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        call(client, headers, "search", query="budget", collections='["finance"]')
    event = _records(config)[-1]
    assert event["requested_collections"] == event["effective_collections"] == ["finance"]


def test_denials_are_logged_once(key):
    config = load_config()
    config = replace(config, audit=replace(config.audit, log_queries=True))
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        start = len(_records(config))
        assert client.post("/mcp").status_code == 401
        assert client.post("/mcp", headers={**headers, "Host": "invalid.example"}).status_code == 403
        denied = client.post("/mcp", headers={**headers, "Origin": "https://invalid.example"})
        assert denied.status_code == 403
        assert client.post("/mcp", headers=headers, params={"key": key}).status_code == 401
        with open_catalog(config.data_dir) as db:
            revoke_key(db, str(db.execute("SELECT id FROM api_keys").fetchone()[0]))
        response = rpc(client, headers, "tools/call", {
            "name": "search", "arguments": {"query": "private revoked request"},
        })
        assert response.status_code == 401
    events = _records(config)[start:]
    assert [event["outcome"] for event in events] == ["denied"] * 5
    assert all(event["result_count"] == 0 for event in events)
    assert key not in json.dumps(events)
    assert events[-1]["key_hint"] == "mnv_…" + key[-4:]
    assert events[-1]["user"] == "alex"
    assert "private revoked request" not in json.dumps(events)
    assert events[0]["user"] is None and events[0]["key_hint"] is None


def test_timeout_and_rate_limit_audit(key, monkeypatch):
    config = load_config()
    config = replace(config, limits=replace(config.limits, requests_per_minute=3, timeout_s=0.1))
    release = Event()
    monkeypatch.setattr("mnv.mcp_search.search_stores", lambda *args, **kw: release.wait(5) and [])
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        try:
            failed = rpc(client, headers, "tools/call", {
                "name": "search", "arguments": {"query": "private"},
            })
            assert failed.json()["result"]["isError"]
            assert "timeout" in failed.text
        finally:
            release.set()
        assert rpc(client, headers, "tools/list").status_code == 429
    events = _records(config)[-4:]
    assert [event["outcome"] for event in events] == ["ok", "ok", "error", "denied"]
    assert events[2]["tool"] == "search"
    assert events[2]["result_count"] == events[3]["result_count"] == 0
