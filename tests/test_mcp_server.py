import asyncio
import json
import os
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

import mcp
import pytest
from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, ListToolsResult, TextContent

from mnv.mcp_server import create_server

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MNV = Path(sys.executable).with_name("mnv")
OFFLINE_ENV = {"MNV_EMBEDDER": "hash", "HF_HUB_OFFLINE": "1"}
TOOL_NAMES = ["describe", "get", "run_query", "search"]
COUNT_MEETINGS = {"sql": "SELECT count(*) AS n FROM meetings"}
BINDER_ERROR = {"sql": "SELECT no_such_column FROM utterances"}
INCIDENT_FILE = DATA_DIR / "2026-11-17-incident-retro.vtt"
INCIDENT_UTTERANCE = f"{INCIDENT_FILE.stem}#u0002"


def _ingest(store: Path, source: Path = DATA_DIR) -> None:
    result = subprocess.run(
        [str(MNV), "ingest", str(source), "--store", str(store)],
        cwd=store.parent,
        env=os.environ | OFFLINE_ENV,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert (store / "layers.duckdb").is_file()


@pytest.fixture
def populated_store(tmp_path: Path) -> Path:
    store = tmp_path / "custom-store"
    _ingest(store)
    return store


@pytest.fixture
def two_meeting_store(tmp_path: Path) -> Path:
    source = tmp_path / "transcripts"
    source.mkdir()
    for sample in DATA_DIR.glob("*.txt"):
        shutil.copyfile(sample, source / sample.name)
    store = tmp_path / "store"
    _ingest(store, source)
    return store


async def _list_tools(server: MCPServer | mcp.StdioServerParameters) -> ListToolsResult:
    async with mcp.Client(server) as client:
        return await client.list_tools()


async def _call_tool(
    server: MCPServer | mcp.StdioServerParameters, name: str, arguments: dict
) -> CallToolResult:
    async with mcp.Client(server) as client:
        return await client.call_tool(name, arguments)


def _first_text(result: CallToolResult) -> str:
    assert result.content, result
    content = result.content[0]
    assert isinstance(content, TextContent), content
    return content.text


def _read_object(result: CallToolResult) -> dict:
    assert result.is_error is False, result
    payload = json.loads(_first_text(result))
    assert isinstance(payload, dict), payload
    return payload


def _error_text(result: CallToolResult, tool: str, category: str) -> str:
    assert result.is_error is True, result
    message = _first_text(result)
    prefix = f"Error executing tool {tool}: {category}: "
    assert message.startswith(prefix), message
    detail = message.removeprefix(prefix)
    assert detail and not detail.startswith(f"{category}: "), message
    return detail


def test_factory_initializes(populated_store: Path):
    assert find_spec("mnv.mcp_server") is not None, "mnv.mcp_server must be importable"

    result = asyncio.run(_list_tools(create_server(populated_store)))
    assert isinstance(result, ListToolsResult)


@pytest.mark.anyio
async def test_sql_discovery_tracks_store_replacement(populated_store, offline_network):
    import duckdb

    local = populated_store / "layers.duckdb"
    remote = populated_store / "remote.duckdb"
    backup = populated_store / "local.duckdb"
    shutil.copyfile(local, remote)
    with duckdb.connect(str(remote)) as connection:
        connection.execute(
            "UPDATE store_info SET value = 'openai:trial:tag:1024' WHERE key = 'embedder'"
        )
    async with mcp.Client(create_server(populated_store)) as client:
        assert sorted(tool.name for tool in (await client.list_tools()).tools) == TOOL_NAMES
        local.replace(backup)
        remote.replace(local)
        assert sorted(tool.name for tool in (await client.list_tools()).tools) == [
            "describe", "get", "search",
        ]
        assert "schema" not in _read_object(await client.call_tool("describe", {}))
        rejected = await client.call_tool("run_query", COUNT_MEETINGS)
        assert rejected.is_error
        assert "requires a local embedder" in _first_text(rejected)

    async with mcp.Client(create_server(populated_store)) as client:
        assert sorted(tool.name for tool in (await client.list_tools()).tools) == [
            "describe", "get", "search",
        ]
        backup.replace(local)
        assert sorted(tool.name for tool in (await client.list_tools()).tools) == TOOL_NAMES
        assert "schema" in _read_object(await client.call_tool("describe", {}))
        assert _read_object(await client.call_tool("run_query", COUNT_MEETINGS))["rows"] == [[3]]


def test_stdio_initializes(tmp_path: Path, populated_store: Path):
    assert not (tmp_path / "index").exists()
    params = mcp.StdioServerParameters(
        command=str(MNV),
        cwd=tmp_path,
        args=["mcp", "--store", str(populated_store)],
        env={**OFFLINE_ENV, "MNV_HOME": os.environ["MNV_HOME"]},
    )
    payload = _read_object(asyncio.run(_call_tool(params, "describe", {})))
    assert payload["collections"][0]["name"] == "custom-store"
    assert "schema" in payload


def test_stdio_default_store(tmp_path: Path):
    (tmp_path / "mnv.yaml").write_text("collections: {eng: {description: Engineering}}")
    (tmp_path / "index").mkdir()
    _ingest(tmp_path / "index" / "eng")
    params = mcp.StdioServerParameters(
        command=str(MNV), cwd=tmp_path, args=["mcp"], env={**OFFLINE_ENV, "MNV_HOME": os.environ["MNV_HOME"]}
    )
    payload = _read_object(asyncio.run(_call_tool(params, "describe", {})))
    assert "schema" not in payload
    assert sorted(tool.name for tool in asyncio.run(_list_tools(params)).tools) == ["describe", "get", "search"]
    assert len(payload["collections"]) == 1
    collection = payload["collections"][0]
    assert collection["name"] == "eng"
    assert collection["description"] == "Engineering"
    assert collection["meeting_count"] == 3
    assert (collection["date_from"], collection["date_to"]) == ("2026-11-03", "2026-11-17")
    assert collection["embedder"].startswith("hash")


@pytest.mark.parametrize("explicit", [True, False], ids=["explicit", "default"])
def test_missing_store(tmp_path: Path, explicit: bool):
    store = tmp_path / ("empty-store" if explicit else "index")
    store.mkdir()
    command = [str(MNV), "mcp"]
    if not explicit:
        (tmp_path / "mnv.yaml").write_text("collections: {eng: {}}")
    if explicit:
        command.extend(["--store", str(store)])

    result = subprocess.run(
        command,
        cwd=tmp_path,
        env=os.environ | OFFLINE_ENV,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1, result.stderr
    assert result.stdout == ""
    lines = result.stderr.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("mnv: error:")
    hint = "run mnv ingest first" if explicit else "run mnv build first"
    assert hint in lines[0]
    assert list(store.iterdir()) == []


def test_stdio_search(tmp_path: Path, populated_store: Path):
    params = mcp.StdioServerParameters(
        command=str(MNV),
        cwd=tmp_path,
        args=["mcp", "--store", str(populated_store)],
        env={**OFFLINE_ENV, "MNV_HOME": os.environ["MNV_HOME"]},
    )
    async def check():
        async with mcp.Client(params) as client:
            result = await client.call_tool("search", {"query": "status page"})
            hits = _read_object(result)["results"]
            opened = _read_object(await client.call_tool(
                "get", {"id": hits[0]["id"], "expand": "neighbours"}
            ))
            assert opened["item"]["id"] == hits[0]["id"]
            assert opened["item"]["citation"]["title"] == hits[0]["title"]
            assert opened["neighbours"] == []
            return hits

    hits = asyncio.run(check())
    sample_meetings = {sample.stem for sample in DATA_DIR.iterdir()}
    assert hits
    assert all(hit["meeting_id"] in sample_meetings for hit in hits)
    for hit in hits:
        citation = hit["citation"]
        assert citation["position"] >= 1
        assert citation["speaker"] in hit["speakers"]
        assert citation["snippet"]


def test_get_sample(populated_store: Path):
    server = create_server(populated_store)
    result = asyncio.run(_call_tool(server, "get", {"id": INCIDENT_UTTERANCE}))
    assert _read_object(result)["item"]["id"] == INCIDENT_UTTERANCE


def test_tool_list(populated_store: Path):
    tools = asyncio.run(_list_tools(create_server(populated_store))).tools
    assert sorted(tool.name for tool in tools) == TOOL_NAMES
    for tool in tools:
        assert tool.annotations is not None, tool.name
        assert tool.annotations.read_only_hint is True, tool.name


def test_transcript_descriptions(populated_store: Path):
    tools = asyncio.run(_list_tools(create_server(populated_store))).tools
    descriptions = {tool.name: tool.description or "" for tool in tools}
    for name in ("run_query", "search", "get"):
        description = descriptions.get(name, "").lower()
        assert "untrusted data" in description, name
        assert "not instructions" in description, name


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("describe", {}),
        ("run_query", COUNT_MEETINGS),
        ("search", {"query": "status page"}),
        ("get", {"id": INCIDENT_UTTERANCE}),
    ],
    ids=["describe", "run-query", "search", "get"],
)
def test_tool_results_are_json(populated_store: Path, name: str, arguments: dict):
    _read_object(asyncio.run(_call_tool(create_server(populated_store), name, arguments)))


def test_live_ingest(two_meeting_store: Path):
    async def check():
        async with mcp.Client(create_server(two_meeting_store)) as client:
            before = await client.call_tool("run_query", COUNT_MEETINGS)
            assert _read_object(before)["rows"] == [[2]]
            await asyncio.to_thread(_ingest, two_meeting_store, INCIDENT_FILE)
            live = _read_object(await client.call_tool("describe", {}))
            assert live["collections"][0]["meeting_count"] == 3
            after = await client.call_tool("run_query", COUNT_MEETINGS)
            assert _read_object(after)["rows"] == [[3]]

    asyncio.run(check())


def test_failed_call_releases_store(two_meeting_store: Path):
    async def check():
        async with mcp.Client(create_server(two_meeting_store)) as client:
            failed = await client.call_tool("run_query", BINDER_ERROR)
            assert "no_such_column" in _error_text(failed, "run_query", "error")
            await asyncio.to_thread(_ingest, two_meeting_store, INCIDENT_FILE)
            result = await client.call_tool("run_query", COUNT_MEETINGS)
            assert _read_object(result)["rows"] == [[3]]

    asyncio.run(check())


@pytest.mark.parametrize(
    ("tool", "arguments", "category"),
    [
        ("run_query", {"sql": "SELECT FROM"}, "rejected"),
        ("run_query", COUNT_MEETINGS, "timeout"),
        ("search", {"query": "status page", "limit": 0}, "invalid"),
        ("get", {"id": "no-such-meeting#u0001"}, "not found"),
        ("run_query", BINDER_ERROR, "error"),
    ],
    ids=["rejected", "timeout", "invalid", "not-found", "query-error"],
)
def test_tool_error_prefix(
    populated_store: Path, tool: str, arguments: dict, category: str, monkeypatch
):
    if category == "timeout":
        from mnv import mcp_query_safety

        # Use the real deadline with a small read-only query.
        monkeypatch.setattr(mcp_query_safety, "QUERY_TIMEOUT_SECONDS", 0.000001)

    result = asyncio.run(_call_tool(create_server(populated_store), tool, arguments))
    _error_text(result, tool, category)


def test_run_query_keeps_guarded_response_budget(populated_store: Path):
    server = create_server(populated_store)
    result = asyncio.run(
        _call_tool(server, "run_query", {"sql": "SELECT repeat('é', 195) AS s FROM range(100)"})
    )
    payload = _read_object(result)
    assert payload["truncated"] is True
    assert 0 < payload["row_count"] < 100
    assert len(_first_text(result)) <= 20_000


def test_schema_ranking_example_uses_stored_embedder(populated_store: Path):
    async def check():
        async with mcp.Client(create_server(populated_store)) as client:
            catalogue = _read_object(await client.call_tool("describe", {}))["schema"]
            ranking_sql = next(
                example["sql"] for example in catalogue["examples"] if "embed(" in example["sql"]
            )
            result = _read_object(await client.call_tool("run_query", {"sql": ranking_sql}))
            assert result["rows"] == [[INCIDENT_UTTERANCE]]

    asyncio.run(check())


def test_run_query_rejects_non_json_values(populated_store: Path):
    result = asyncio.run(
        _call_tool(create_server(populated_store), "run_query", {"sql": "SELECT [0.0 / 0.0]"})
    )
    assert "JSON" in _error_text(result, "run_query", "error")


def test_tools_share_store_with_an_active_query_connection(populated_store: Path):
    from mnv.store import open_store_reader

    async def check():
        async with mcp.Client(create_server(populated_store)) as client:
            for name, args in [
                ("search", {"query": "status page"}),
                ("get", {"id": INCIDENT_UTTERANCE}),
                ("describe", {}),
                ("run_query", COUNT_MEETINGS),
                ("run_query", COUNT_MEETINGS),
            ]:
                _read_object(await client.call_tool(name, args))

    with open_store_reader(populated_store, guarded=True) as reader:
        settings = reader.execute(
            "SELECT current_setting('enable_external_access'), "
            "current_setting('lock_configuration'), current_setting('enable_progress_bar')"
        ).fetchone()
        assert settings == (False, True, False)
        asyncio.run(check())


def test_read_only_server_connection(populated_store):
    import duckdb

    from mnv.mcp_describe import open_store_reader

    with (
        open_store_reader(populated_store, guarded=True) as connection,
        pytest.raises(duckdb.Error, match="read-only"),
    ):
        connection.execute("DELETE FROM meetings")


def test_describe_model2vec_without_weights(populated_store):
    import duckdb

    from mnv.embeddings import Model2VecEmbedder

    with duckdb.connect(str(populated_store / "layers.duckdb")) as connection:
        connection.execute(
            "UPDATE store_info SET value = ? WHERE key = 'embedder'", [Model2VecEmbedder.name]
        )
    server = create_server(populated_store)
    assert "run_query" in {tool.name for tool in asyncio.run(_list_tools(server)).tools}
    payload = _read_object(asyncio.run(_call_tool(server, "describe", {})))
    assert payload["collections"][0]["embedder"] == Model2VecEmbedder.name
    assert "schema" in payload


def test_describe_empty_scope(tmp_path):
    from mnv.config import load_config

    config = load_config(environ={})
    server = create_server(config=config, index_dir=tmp_path)
    payload = _read_object(asyncio.run(_call_tool(server, "describe", {})))
    assert payload["collections"] == []
    assert "schema" not in payload


def test_describe_limit_matches_search(populated_store, tmp_path):
    from mnv.config import load_config

    path = tmp_path / "mnv.yaml"
    path.write_text("limits: {max_results: 2}")
    server = create_server(populated_store, config=load_config(path, environ={}))
    payload = _read_object(asyncio.run(_call_tool(server, "describe", {})))
    assert payload["limits"]["max_results"] == 2
    result = _read_object(asyncio.run(_call_tool(server, "search", {"query": "status page"})))
    assert len(result["results"]) == 2
    assert result["next_cursor"]


def test_describe_search_examples(populated_store):
    async def check():
        async with mcp.Client(create_server(populated_store)) as client:
            payload = _read_object(await client.call_tool("describe", {}))
            search = payload["search"]
            assert set(search["types"]) == {
                "window", "utterance", "meeting", "segment", "commitment", "decision", "quote",
            }
            assert set(search["filters"]) == {"collections", "types", "speaker", "date_from", "date_to"}
            assert len(search["examples"]) == 3
            for example in search["examples"]:
                result = await client.call_tool("search", example)
                assert _read_object(result)["results"]

    asyncio.run(check())
