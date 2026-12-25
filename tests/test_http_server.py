import json
from itertools import count

from fastapi.testclient import TestClient
from mcp.types import LATEST_PROTOCOL_VERSION

from mnv.catalog import open_catalog
from mnv.cli import main
from mnv.config import load_config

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


def test_first_admin_describes_all_stores(two_collections, capsys):
    assert main(["users", "add", "alex", "--admin"]) == 0
    assert main(["keys", "create", "--user", "alex"]) == 0
    key = capsys.readouterr().out.strip()
    config = load_config()
    from mnv.http_server import create_app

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
