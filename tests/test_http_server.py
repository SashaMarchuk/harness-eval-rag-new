import json
from itertools import count

import pytest
from fastapi.testclient import TestClient
from mcp.types import LATEST_PROTOCOL_VERSION

from mnv.catalog import open_catalog
from mnv.cli import main
from mnv.config import load_config
from mnv.http_server import create_app

_ids = count(1)


def rpc(client, headers, method, params=None):
    message = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if not method.startswith("notifications/"):
        message["id"] = next(_ids)
    return client.post("/mcp", headers=headers, json=message)


def initialize(client, key):
    headers = {
        "Authorization": f"Bearer {key}",
        "Accept": "application/json, text/event-stream",
    }
    response = rpc(client, headers, "initialize", {
        "protocolVersion": LATEST_PROTOCOL_VERSION,
        "capabilities": {},
        "clientInfo": {"name": "integration", "version": "1"},
    })
    assert response.status_code == 200
    headers["Mcp-Session-Id"] = response.headers["Mcp-Session-Id"]
    headers["MCP-Protocol-Version"] = response.json()["result"]["protocolVersion"]
    assert rpc(client, headers, "notifications/initialized").status_code == 202
    return headers


def call(client, headers, tool, **arguments):
    response = rpc(client, headers, "tools/call", {"name": tool, "arguments": arguments})
    assert response.status_code == 200
    result = response.json()["result"]
    assert not result["isError"], result
    return json.loads(result["content"][0]["text"])


def test_first_admin_describes_all_stores(access_collections, capsys):
    assert main(["users", "add", "alex", "--admin"]) == 0
    assert main(["keys", "create", "--user", "alex"]) == 0
    key = capsys.readouterr().out.strip()
    config = load_config()
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        headers = initialize(client, key)
        tools = rpc(client, headers, "tools/list").json()["result"]["tools"]
        describe = next(tool for tool in tools if tool["name"] == "describe")
        assert describe["inputSchema"]["properties"] == {}
        assert describe["annotations"]["readOnlyHint"]
        result = call(client, headers, "describe")
        eng, finance = result["collections"]
        assert eng["name"] == "eng"
        assert eng["description"] == "Engineering work."
        assert eng["meeting_count"] == 2
        assert eng["date_from"] == "2026-01-05"
        assert eng["date_to"] == "2026-01-12"
        assert finance["name"] == "finance"
        assert finance["meeting_count"] == 1
        assert "schema" not in result
    with open_catalog(config.data_dir) as db:
        assert db.execute("SELECT last_used_at FROM api_keys").fetchone()[0]


@pytest.fixture
def service(access_collections, capsys):
    assert main(["users", "add", "alex", "--admin"]) == 0
    assert main(["users", "add", "bea"]) == 0

    def issue(user, *options):
        assert main(["keys", "create", "--user", user, *options]) == 0
        return capsys.readouterr().out.strip()

    with TestClient(create_app(load_config()), base_url="http://localhost:8765") as client:
        yield client, issue


def test_invalid_credentials_never_open_stores(service, monkeypatch):
    client, issue = service
    active = issue("alex")
    expired = issue("alex", "--expires", "2000-01-01")
    disabled = issue("bea")
    assert main(["users", "set", "bea", "--disable"]) == 0
    headers = initialize(client, active)
    opened = []
    monkeypatch.setattr("mnv.mcp_describe.open_store_reader", lambda *args, **kw: opened.append(args))
    for value in (
        "", "Basic " + active, "Bearer", "Bearer " + active + " extra",
        "Bearer mnv_unknown", f"Bearer {expired}", f"Bearer {disabled}",
    ):
        response = rpc(client, {**headers, "Authorization": value}, "tools/call", {
            "name": "describe", "arguments": {},
        })
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
    for method in ("GET", "POST", "DELETE", "OPTIONS"):
        response = client.request(method, "/mcp")
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
    for supplied in ({}, headers):
        response = client.post("/mcp", headers=supplied, params={"key": active})
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
        assert active not in response.text
    assert not opened


def test_session_ownership_and_live_revocation(service, capsys):
    client, issue = service
    alex = initialize(client, issue("alex"))
    bea = initialize(client, issue("bea"))
    foreign = {**alex, "Authorization": bea["Authorization"]}
    assert rpc(client, foreign, "tools/list").status_code == 404
    assert client.get("/mcp", headers=foreign).status_code == 404
    assert client.delete("/mcp", headers=foreign).status_code == 404
    assert len(call(client, alex, "describe")["collections"]) == 2
    assert call(client, bea, "describe")["collections"] == []
    assert client.delete("/mcp", headers=bea).status_code == 200
    assert rpc(client, bea, "tools/list").status_code == 404
    capsys.readouterr()
    assert main(["keys", "list"]) == 0
    key_id = json.loads(capsys.readouterr().out)[0]["id"]
    assert main(["keys", "revoke", str(key_id)]) == 0
    response = rpc(client, alex, "tools/list")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
