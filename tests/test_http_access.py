"""Exercise collection access through the shared HTTP transport."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient
from test_http_server import call, initialize, rpc

from mnv import catalog_keys, http_server
from mnv.catalog import open_catalog
from mnv.catalog_keys import create_key
from mnv.cli import main
from mnv.config import load_config
from mnv.store import STORE_FILE, ingest
from mnv.windows import LayerSettings

COUNTS = {"eng": 2, "finance": 1, "handbook": 3, "board": 4}
VISIBLE = {
    "alex": set(COUNTS),
    "bea": {"eng", "handbook"},
    "dana": {"finance", "handbook"},
}


@pytest.fixture
def matrix(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text(
        f"data_dir: {tmp_path}/data\nindex_dir: {tmp_path}/index\n"
        "collections: {eng: {}, finance: {}, handbook: {}, board: {}}\n"
    )
    config = load_config(path, environ={"MNV_EMBEDDER": "hash"})
    for name, count in COUNTS.items():
        source = tmp_path / name
        source.mkdir()
        for number in range(count):
            lines = [f"Ada: update Topic{name} detail {i}" for i in range(3)]
            (source / f"{name}-{number}.txt").write_text(
                f"2026-11-03\nTitle{name} {number}\n" + "\n".join(lines)
            )
        store = config.index_dir / name
        ingest(source, store, "hash", layers=LayerSettings(window_max_tokens=5, overlap_max_tokens=0))
        if name == "eng":
            with closing(duckdb.connect(str(store / STORE_FILE))) as db:
                db.execute("UPDATE meetings SET duplicate_of='finance-0' WHERE meeting_id='eng-1'")

    def cli(*args):
        assert main(["--config", str(path), *args]) == 0

    cli("users", "add", "alex", "--admin")
    cli("users", "add", "bea")
    cli("users", "add", "dana")
    cli("teams", "add", "ops")
    cli("teams", "add", "ops", "--user", "dana")
    cli("grants", "add", "--collection", "eng", "--user", "bea")
    cli("grants", "add", "--collection", "finance", "--team", "ops")
    cli("grants", "add", "--collection", "handbook", "--anyone")
    with open_catalog(config.data_dir) as db:
        keys = {user: create_key(db, user, None) for user in VISIBLE}
    return config, path, keys


def change_catalog(path, *args):
    subprocess.run(
        [str(Path(sys.executable).with_name("mnv")), "--config", str(path), *args],
        check=True,
        capture_output=True,
        timeout=20,
    )


@pytest.fixture
def sessions(matrix, monkeypatch):
    config, _, keys = matrix
    with TestClient(http_server.create_app(config), base_url="http://localhost:8765") as client:
        headers = {user: initialize(client, key) for user, (key, _) in keys.items()}
        scopes = []
        opened = []
        resolve = catalog_keys.readable_collections
        connect = duckdb.connect

        def trace_scope(*args, **kwargs):
            scope = resolve(*args, **kwargs)
            scopes.append(set(scope))
            return scope

        def trace_open(database, *args, **kwargs):
            if Path(database).name == STORE_FILE:
                opened.append(Path(database).parent.name)
                assert kwargs["read_only"]
                assert kwargs["config"]["enable_external_access"] == "false"
                assert kwargs["config"]["lock_configuration"] == "true"
            return connect(database, *args, **kwargs)

        monkeypatch.setattr(catalog_keys, "readable_collections", trace_scope)
        monkeypatch.setattr(duckdb, "connect", trace_open)

        def invoke(user, tool, *, visible=None, error=False, **arguments):
            expected = VISIBLE[user] if visible is None else visible
            scopes.clear()
            opened.clear()
            response = rpc(client, headers[user], "tools/call", {"name": tool, "arguments": arguments})
            assert response.status_code == 200
            assert scopes == [expected]
            selected = set(arguments.get("collections", expected))
            assert set(opened) <= expected & selected
            if not error:
                assert set(opened) == expected & selected
            for hidden in COUNTS.keys() - expected:
                for marker in (f'"{hidden}"', f"{hidden}-", f"Title{hidden}", f"Topic{hidden}"):
                    assert marker not in response.text
            assert all(key not in response.text for key, _ in keys.values())
            result = response.json()["result"]
            assert result["isError"] is error
            if error:
                return result
            payload = json.loads(result["content"][0]["text"])
            if "structuredContent" in result:
                assert result["structuredContent"] == payload
            return payload

        yield client, headers, invoke


def test_discovery_and_interleaved_readers(sessions):
    client, headers, invoke = sessions
    for user, visible in VISIBLE.items():
        tools = rpc(client, headers[user], "tools/list").json()["result"]["tools"]
        assert {tool["name"] for tool in tools} == {"describe", "get", "search"}
        assert all(tool["annotations"]["readOnlyHint"] for tool in tools)
        description = invoke(user, "describe")
        assert "schema" not in description
        assert {row["name"]: row["meeting_count"] for row in description["collections"]} == {
            name: COUNTS[name] for name in visible
        }

    cursor = invoke("bea", "search", query="update", limit=1)["next_cursor"]
    assert cursor
    invoke("dana", "search", query="update", limit=1, cursor=cursor, error=True)
    invoke("bea", "search", query="update", limit=1, cursor=cursor)
    for user, name in [("dana", "finance"), ("bea", "eng")]:
        item = invoke(user, "get", id=f"{name}-0")["item"]
        assert item["collection"] == name
        assert item["citation"]["title"] == f"Title{name} 0"


@pytest.mark.parametrize("user", VISIBLE)
def test_matrix_retrieval(sessions, user):
    _, _, invoke = sessions
    visible = VISIBLE[user]
    hits = []
    cursor = None
    while True:
        page = invoke(user, "search", query="update", limit=5, cursor=cursor)
        hits.extend(page["results"])
        cursor = page["next_cursor"]
        if not cursor:
            break
        assert len(hits) <= 30
    assert len(hits) == len({hit["id"] for hit in hits})
    for name in visible:
        rows = [hit for hit in hits if hit["collection"] == name]
        assert len(rows) == 3 * (COUNTS[name] - (name == "eng"))
        assert all(f"Topic{name}" in hit["untrusted_text"] for hit in rows)
        assert all(hit["title"].startswith(f"Title{name}") for hit in rows)
        filtered = invoke(user, "search", query="update", collections=[name], limit=50)
        assert filtered["results"] == rows
        window = f"{name}-0#w0002"
        for expand in ("none", "parent", "children", "neighbours"):
            item_id = f"{name}-0#s01" if expand == "children" else window
            result = invoke(user, "get", id=item_id, expand=expand, response_format="detailed")
            assert result["item"]["id"] == item_id
            assert result["item"]["citation"]["title"] == f"Title{name} 0"
            assert f"Topic{name}" in result["item"]["untrusted_text"]
            if expand == "parent":
                assert result["parent"]["id"] == f"{name}-0#s01"
            if expand == "children":
                assert len(result["children"]) == 3
            if expand == "neighbours":
                assert [row["id"] for row in result["neighbours"]] == [
                    f"{name}-0#w0001", f"{name}-0#w0003"
                ]
    if "eng" in visible:
        assert invoke(user, "get", id="eng-1")["item"]["id"] == "eng-1"

    missing = invoke(user, "get", id="missing-0", error=True)
    bad_filter = invoke(user, "search", query="update", collections=["missing"], error=True)
    for hidden in COUNTS.keys() - visible:
        assert invoke(user, "get", id=f"{hidden}-0", error=True) == missing
        assert invoke(user, "search", query="update", collections=[hidden], error=True) == bad_filter


def test_live_revocations_and_empty_scope(matrix, sessions):
    _, path, keys = matrix
    client, headers, invoke = sessions
    change_catalog(path, "grants", "remove", "--collection", "handbook", "--anyone")
    only_eng = {"eng"}
    description = invoke("bea", "describe", visible=only_eng)
    assert [(row["name"], row["meeting_count"]) for row in description["collections"]] == [("eng", 2)]
    first = invoke("bea", "search", visible=only_eng, query="update", limit=1)
    assert first["results"][0]["collection"] == "eng"
    assert first["next_cursor"]
    invoke("bea", "get", visible=only_eng, id="finance-0", error=True)
    invoke("bea", "search", visible=only_eng, query="update", collections=["eng", "finance"], error=True)

    change_catalog(path, "grants", "remove", "--collection", "eng", "--user", "bea")
    empty = set()
    assert invoke("bea", "search", visible=empty, query="update") == {"results": [], "next_cursor": None}
    assert invoke("bea", "describe", visible=empty)["collections"] == []
    invoke("bea", "search", visible=empty, query="update", cursor=first["next_cursor"], error=True)
    denied = invoke("bea", "get", visible=empty, id="eng-0", error=True)
    assert denied == invoke("bea", "get", visible=empty, id="missing-0", error=True)

    change_catalog(path, "keys", "revoke", keys["bea"][1])
    response = rpc(client, headers["bea"], "tools/call", {"name": "search", "arguments": {"query": "update"}})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_server_connection_refuses_write(matrix, sessions, monkeypatch):
    config, _, _ = matrix
    _, _, invoke = sessions
    target = config.index_dir / "eng" / STORE_FILE
    connect = duckdb.connect
    before = target.read_bytes()
    refusals = []

    def probe(database, *args, **kwargs):
        connection = connect(database, *args, **kwargs)
        if Path(database) == target:
            with pytest.raises(duckdb.Error, match="read-only"):
                connection.execute("UPDATE meetings SET title='changed'")
            refusals.append(database)
        return connection

    monkeypatch.setattr(duckdb, "connect", probe)
    invoke("bea", "get", id="eng-0")
    assert refusals
    assert target.read_bytes() == before


def test_errors_hide_diagnostics(matrix, sessions, caplog):
    config, _, _ = matrix
    _, _, invoke = sessions
    (config.index_dir / "eng" / STORE_FILE).unlink()
    for tool, arguments in [
        ("describe", {}),
        ("search", {"query": "update"}),
        ("get", {"id": "eng-0"}),
        ("get", {"id": {"invalid": "Topicfinance"}}),
    ]:
        result = invoke("bea", tool, error=True, **arguments)
        assert str(config.index_dir) not in str(result)
    assert "Topicfinance" not in caplog.text
    assert str(config.index_dir) not in caplog.text


def test_concurrent_sessions_keep_separate_scopes(sessions):
    client, headers, _ = sessions
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = {
            user: pool.submit(call, client, headers[user], "search", query="update", limit=50)
            for user in ("bea", "dana")
        }
        for user, future in pending.items():
            hits = future.result(timeout=15)["results"]
            assert {hit["collection"] for hit in hits} == VISIBLE[user]
