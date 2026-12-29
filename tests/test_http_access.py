"""Exercise collection access through the shared HTTP transport."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import duckdb
import pytest
import yaml
from fastapi.testclient import TestClient
from test_http_server import call, initialize, rpc

from mnv import catalog_keys, http_server
from mnv.catalog import open_catalog
from mnv.catalog_keys import create_key
from mnv.cli import main
from mnv.config import load_config
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.find import Filters, rank_candidates, resolve_stores
from mnv.store import STORE_FILE, ingest
from mnv.windows import LayerSettings

COUNTS = {"eng": 2, "finance": 1, "handbook": 3, "board": 4}
VISIBLE = {
    "alex": set(COUNTS),
    "bea": {"eng", "handbook"},
    "dana": {"finance", "handbook"},
}


@pytest.fixture
def matrix(tmp_path, request, monkeypatch):
    path = tmp_path / "mnv.yaml"
    # Record the exact input at the provider boundary, including the window IDs.
    script = tmp_path / "record_answer.py"
    script.write_text(
        "import pathlib, sys\n"
        "pathlib.Path(sys.argv[1]).write_text(sys.stdin.read())\n"
        "print(sys.argv[2])\n"
    )
    reply = {"claims": [{"text": "An update.", "citations": ["eng-0#w0001"]}]}
    command = [sys.executable, str(script), str(tmp_path / "prompt"), json.dumps(reply)]
    path.write_text(
        f"data_dir: {tmp_path}/data\nindex_dir: {tmp_path}/index\n"
        "collections: {eng: {}, finance: {}, handbook: {}, board: {}}\n"
        + yaml.safe_dump({
            # The access matrix compares identical scores across collection subsets.
            **({} if getattr(request, "param", False) else {"search": {"fusion": "rrf"}}),
            "models": {"answer": {"type": "command", "argv": command}},
            "answer": {"context_k": 20},
        })
    )
    monkeypatch.delenv("MNV_EMBEDDER")
    # Keep the production model selection and use deterministic vectors offline.
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda self, **kw: None)
    monkeypatch.setattr(Model2VecEmbedder, "embed", HashEmbedder.embed)
    monkeypatch.setattr(Model2VecEmbedder, "embed_query", HashEmbedder.embed_query)
    index_config = tmp_path / "index.yaml"
    index_config.write_text("language: {mode: multilingual}\n")
    indexing = load_config(index_config)
    config = load_config(path)
    for name, count in COUNTS.items():
        source = tmp_path / name
        source.mkdir()
        for number in range(count):
            lines = [f"Ada: update Topic{name} detail {i}" for i in range(3)]
            if getattr(request, "param", False) and name == "board" and number == 0:
                lines[0] = "Ada: update cobalt orchid"
            (source / f"{name}-{number}.txt").write_text(
                f"2026-11-03\nTitle{name} {number}\n" + "\n".join(lines)
            )
        store = config.index_dir / name
        ingest(source, store, role=indexing.models["embed"], config=indexing,
               layers=LayerSettings(window_max_tokens=5, overlap_max_tokens=0))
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
    with TestClient(http_server.create_app(config, allow_isolated_commands=True), base_url="http://localhost:8765") as client:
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
            if tool == "ask":
                response = client.post("/api/ask", headers=headers[user], json=arguments)
            else:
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
            if tool == "ask":
                return response.json()
            result = response.json()["result"]
            assert result["isError"] is error
            if error:
                return result
            payload = json.loads(result["content"][0]["text"])
            if "structuredContent" in result:
                assert result["structuredContent"] == payload
            return payload

        yield client, headers, invoke


@pytest.mark.parametrize("matrix", [True], indirect=True)
def test_default_scores_use_only_readable_stores(matrix):
    config, path, keys = matrix
    assert "search" not in yaml.safe_load(path.read_text())
    assert config.search.fusion == "convex"
    query = "update cobalt orchid"
    ranked, _ = rank_candidates(
        resolve_stores(config), query, Filters(), role=config.models["embed"],
        config=config, detect_language=True,
    )
    for field in ("keyword", "vector"):
        best = max(getattr(row, field) for row in ranked)
        assert {row.hit.collection for row in ranked if getattr(row, field) == best} == {"board"}

    def results(server_config, user):
        with TestClient(
            http_server.create_app(server_config, allow_isolated_commands=True),
            base_url="http://localhost:8765",
        ) as client:
            headers = initialize(client, keys[user][0])
            responses = []
            for selection in ({}, {"collections": sorted(VISIBLE[user] - {"handbook"})}):
                response = rpc(client, headers, "tools/call", {
                    "name": "search", "arguments": {"query": query, "limit": 50, **selection},
                })
                result = response.json()["result"]
                assert not result["isError"]
                hits = json.loads(result["content"][0]["text"])["results"]
                assert hits
                answer = client.post("/api/ask", headers=headers, json={"question": query, **selection})
                assert answer.status_code == 200
                prompt = path.with_name("prompt")
                responses.append((hits, answer.json(), prompt.read_text()))
                prompt.unlink()
            return responses

    for user, visible in VISIBLE.items():
        restricted = replace(config, collections={name: config.collections[name] for name in visible})
        assert results(config, user) == results(restricted, user)


def test_discovery_and_interleaved_readers(sessions):
    client, headers, invoke = sessions
    for user, visible in VISIBLE.items():
        tools = rpc(client, headers[user], "tools/list").json()["result"]["tools"]
        names = {tool["name"] for tool in tools}
        assert "run_query" not in names
        assert names == {"describe", "get", "search"}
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

    answer = invoke(user, "ask", question="update")
    assert answer["abstained"] == ("eng" not in visible)
    for claim in answer["claims"]:
        assert all(citation["collection"] in visible for citation in claim["citations"])
    assert all(hit["collection"] in visible for hit in answer["closest_hits"])

    missing = invoke(user, "get", id="missing-0", error=True)
    bad_filter = invoke(user, "search", query="update", collections=["missing"], error=True)
    for hidden in COUNTS.keys() - visible:
        assert invoke(user, "get", id=f"{hidden}-0", error=True) == missing
        assert invoke(user, "search", query="update", collections=[hidden], error=True) == bad_filter


def test_answers_respect_access(matrix, sessions):
    _, path, _ = matrix
    _, _, invoke = sessions
    prompt = path.with_name("prompt")
    for user, visible in VISIBLE.items():
        filters = [None, ["eng", "finance", "missing"], [], *([name] for name in COUNTS)]
        for names in filters:
            args = {} if names is None else {"collections": names}
            expected = visible if names is None else visible.intersection(names)
            result = invoke(user, "ask", question="update", **args)
            assert result["abstained"] == ("eng" not in expected)
            if not expected:
                assert not prompt.exists()
                assert result["claims"] == result["closest_hits"] == []
                continue
            text = prompt.read_text()
            prompt.unlink()
            output = json.dumps(result)
            for name in COUNTS:
                assert (f"Topic{name}" in text) == (name in expected)
                assert (f"ID: {name}-0#" in text) == (name in expected)
                if name not in expected:
                    assert f"Title{name}" not in text and f"{name}-" not in text
                    assert f"{name}-" not in output and f"Title{name}" not in output
                    assert f"Topic{name}" not in output
            claim, = result["claims"]
            assert claim["uncited"] == ("eng" not in expected)
            assert {c["collection"] for c in claim["citations"]} == expected & {"eng"}
            if result["abstained"]:
                assert {hit["collection"] for hit in result["closest_hits"]} == expected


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
    answer = invoke("bea", "ask", visible=only_eng, question="update")
    assert answer["claims"][0]["citations"][0]["collection"] == "eng"

    change_catalog(path, "grants", "remove", "--collection", "eng", "--user", "bea")
    empty = set()
    assert invoke("bea", "search", visible=empty, query="update") == {"results": [], "next_cursor": None}
    assert invoke("bea", "describe", visible=empty)["collections"] == []
    invoke("bea", "search", visible=empty, query="update", cursor=first["next_cursor"], error=True)
    denied = invoke("bea", "get", visible=empty, id="eng-0", error=True)
    assert denied == invoke("bea", "get", visible=empty, id="missing-0", error=True)
    answer = invoke("bea", "ask", visible=empty, question="update")
    assert answer["abstained"] and not answer["claims"] and not answer["closest_hits"]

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
    client, headers, invoke = sessions
    (config.index_dir / "eng" / STORE_FILE).unlink()
    response = client.post("/api/ask", headers=headers["bea"], json={"question": "Topicfinance"})
    assert response.status_code == 503
    assert "Topicfinance" not in response.text and str(config.index_dir) not in response.text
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
