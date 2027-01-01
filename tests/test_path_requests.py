"""SEC-003 request matrix. Run the permanent Python audit hook in a child process."""

import asyncio
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from fastapi.testclient import TestClient
from mcp import Client
from test_http_server import initialize, rpc

from mnv.api import create_app
from mnv.catalog import open_catalog
from mnv.catalog_keys import create_key
from mnv.config import load_config
from mnv.http_server import create_app as shared_app
from mnv.mcp_server import create_server


def test_request_escapes(two_collections):
    subprocess.run([sys.executable, str(Path(__file__).resolve())], check=True)


def _matrix(outside):
    return {
        "parent": "../outside.txt",
        "absolute": str(outside),
        "link": "link/outside.txt",
        "drive": r"C:\outside.txt",
        "drive-relative": "C:outside.txt",
        "unc": r"\\host\share\outside.txt",
        "encoded": "%2e%2e%2foutside.txt",
        "encoded-parent": "%2e%2e",
        "mixed-parent": ".%2E",
        "double-encoded": "%252e%252e%252foutside.txt",
    }


async def _stdio(store, outside, matrix):
    async with Client(create_server(store)) as client:
        tools = {
            tool.name: tool.input_schema["properties"] for tool in (await client.list_tools()).tools
        }
        assert set(tools) == {"describe", "search", "get", "run_query"}
        assert all(
            not {"path", "file", "store", "index_dir"} & fields.keys() for fields in tools.values()
        )
        for form, value in matrix.items():
            for tool, args in (
                ("get", {"id": value}),
                ("search", {"query": "budget", "collections": [value]}),
            ):
                result = await client.call_tool(tool, args)
                assert result.is_error and len(result.content) == 1, (tool, form)
        sql = "SELECT * FROM read_csv('" + str(outside).replace("'", "''") + "')"
        result = await client.call_tool("run_query", {"sql": sql})
        assert result.is_error
        assert "rejected: a query cannot read the function read_csv" in result.content[0].text


def _http(api, shared, headers, matrix):
    tools = rpc(shared, headers, "tools/list").json()["result"]["tools"]
    assert {tool["name"] for tool in tools} == {"describe", "search", "get"}
    for tool in tools:
        fields = tool["inputSchema"]["properties"]
        assert not {"path", "file", "store", "index_dir"} & fields.keys()
    for form, value in matrix.items():
        segment = value if "encoded" in form else quote(value, safe="")
        for route in ("/api/meetings/", "/meetings/", "/static/"):
            assert api.get(route + segment).status_code == 404, (route, form)
            assert api.get(route + value).status_code == 404, (route, form)
        assert shared.get("/static/" + segment, headers=headers).status_code == 404, form
        for client, auth in ((api, {}), (shared, headers)):
            response = client.post("/api/upload", headers=auth, files={"file": (value, b"data")})
            assert response.status_code == 404, form
        response = shared.post(
            "/api/ask", headers=headers, json={"question": "budget", "collections": [value]}
        )
        assert response.status_code == 400, form
        for tool, arguments in (
            ("search", {"query": "budget", "collections": [value]}),
            ("get", {"id": value}),
        ):
            result = rpc(shared, headers, "tools/call", {"name": tool, "arguments": arguments})
            error = result.json()["result"]
            assert error["isError"] and len(error["content"]) == 1, (tool, form)


def _run():
    config = load_config()
    with open_catalog(config.data_dir) as db:
        db.execute("INSERT INTO users(name, is_admin) VALUES ('admin', 1)")
        key, _ = create_key(db, "admin", None)
    root = Path("index").resolve()
    outside = root.parent / "outside.txt"
    external_store = root.parent / "eng"
    outside.write_text("name\nsentinel\n")
    (root / "link").symlink_to(outside.parent, target_is_directory=True)
    matrix = _matrix(outside)
    events = []

    def audit(event, args):
        if event != "open" or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        target = Path(os.fsdecode(args[0])).resolve()
        if target == outside or target.is_relative_to(external_store):
            events.append(args)

    with TestClient(create_app(root)) as api, TestClient(
        shared_app(config), base_url="http://localhost:8765"
    ) as shared:
        headers = initialize(shared, key)
        sys.addaudithook(audit)
        (root / "link" / outside.name).read_bytes()
        assert len(events) == 1 and isinstance(events[0][2], int)
        events.clear()
        try:
            _http(api, shared, headers, matrix)
            asyncio.run(_stdio(root / "eng", outside, matrix))
            # The guard resolves authorized stores before dispatching either endpoint.
            (root / "eng").rename(external_store)
            (root / "eng").symlink_to(external_store, target_is_directory=True)
            response = shared.post("/api/ask", headers=headers, json={"question": "budget"})
            assert response.status_code == 503
            assert response.content == b""
        finally:
            assert not events, events
    assert outside.read_text() == "name\nsentinel\n"


if __name__ == "__main__":
    _run()
