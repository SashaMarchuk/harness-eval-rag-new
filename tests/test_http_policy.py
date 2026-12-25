"""Shared listener and browser boundary tests."""

from dataclasses import replace

import pytest
import uvicorn
from fastapi.testclient import TestClient

from mnv.cli import main
from mnv.config import load_config


@pytest.mark.parametrize("options, host, port", [
    ([], "127.0.0.1", 8765),
    (["--host", "0.0.0.0", "--port", "9001"], "0.0.0.0", 9001),
])
def test_shared_listener(monkeypatch, tmp_path, options, host, port):
    monkeypatch.chdir(tmp_path)
    calls = []
    monkeypatch.setattr(uvicorn, "run", lambda app, **kw: calls.append(kw))
    assert main(["server", *options]) == 0
    (run,) = calls
    assert (run["host"], run["port"], run["workers"]) == (host, port, 1)
    assert run["access_log"] is False


@pytest.mark.parametrize("options, allowed", [([], False), (["--allow-isolated-commands"], True)])
def test_server_command_opt_in(monkeypatch, tmp_path, options, allowed):
    monkeypatch.chdir(tmp_path)
    flags = []

    def capture(config, *, allow_isolated_commands=False):
        flags.append(allow_isolated_commands)

    monkeypatch.setattr("mnv.http_server.create_app", capture)
    monkeypatch.setattr(uvicorn, "run", lambda app, **kw: None)
    assert main(["server", *options]) == 0
    assert flags == [allowed]


def test_host_origin_and_route_boundary(tmp_path):
    from mnv.catalog import open_catalog
    from mnv.catalog_keys import create_key
    from mnv.http_server import create_app

    config = replace(load_config(environ={}), data_dir=tmp_path)
    with open_catalog(tmp_path) as db:
        db.execute("INSERT INTO users(name) VALUES ('sam')")
        key, _ = create_key(db, "sam", None)
    auth = {"Authorization": f"Bearer {key}"}
    with TestClient(create_app(config), base_url="http://localhost:8765", headers=auth) as client:
        for headers in ({"Host": "localhost.example:8765"}, {"Host": "localhost:bad"},
                        {"Origin": "https://evil.example"}, {"Origin": "null"}):
            assert client.post("/mcp", json={}, headers=headers).status_code == 403
            assert client.post("/api/ask", json={"question": "q"}, headers=headers).status_code == 403
        response = client.post("/api/ask", json={"question": "q"})
        assert response.status_code == 200 and response.json()["abstained"]
        for host in ("localhost", "localhost:8765", "127.0.0.1:80"):
            assert client.get("/api/search", headers={"Host": host}).status_code == 404
        for path in ("/", "/docs", "/openapi.json", "/users"):
            assert client.get(path).status_code == 404

    proxy = replace(config.server, allowed_hosts=("notes.example",),
                    allowed_origins=("https://client.example",))
    with TestClient(create_app(replace(config, server=proxy)), base_url="https://notes.example",
                    headers=auth) as client:
        assert client.get("/", headers={"Origin": "https://client.example"}).status_code == 404
        assert client.get("/", headers={"Host": "localhost:8765"}).status_code == 403
        assert client.get("/", headers={"Origin": "https://other.example"}).status_code == 403
