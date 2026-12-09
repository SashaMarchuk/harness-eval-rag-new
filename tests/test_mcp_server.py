import asyncio
import os
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

import mcp
import pytest
from mcp.server.mcpserver import MCPServer
from mcp.types import ListToolsResult

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MNV = Path(sys.executable).with_name("mnv")
OFFLINE_ENV = {"MNV_EMBEDDER": "hash", "HF_HUB_OFFLINE": "1"}


def _ingest(store: Path) -> None:
    result = subprocess.run(
        [str(MNV), "ingest", str(DATA_DIR), "--store", str(store)],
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


async def _list_tools(server: MCPServer | mcp.StdioServerParameters) -> ListToolsResult:
    async with mcp.Client(server) as client:
        return await client.list_tools()


def test_factory_initializes(populated_store: Path):
    assert find_spec("mnv.mcp_server") is not None, "mnv.mcp_server must be importable"

    from mnv.mcp_server import create_server

    result = asyncio.run(_list_tools(create_server(populated_store)))
    assert isinstance(result, ListToolsResult)


def test_stdio_initializes(tmp_path: Path, populated_store: Path):
    assert not (tmp_path / "index").exists()
    params = mcp.StdioServerParameters(
        command=str(MNV),
        cwd=tmp_path,
        args=["mcp", "--store", str(populated_store)],
        env=OFFLINE_ENV,
    )
    assert isinstance(asyncio.run(_list_tools(params)), ListToolsResult)


def test_stdio_default_store(tmp_path: Path):
    _ingest(tmp_path / "index")
    params = mcp.StdioServerParameters(
        command=str(MNV), cwd=tmp_path, args=["mcp"], env=OFFLINE_ENV
    )
    assert isinstance(asyncio.run(_list_tools(params)), ListToolsResult)


@pytest.mark.parametrize("explicit", [True, False], ids=["explicit", "default"])
def test_missing_store(tmp_path: Path, explicit: bool):
    store = tmp_path / ("empty-store" if explicit else "index")
    store.mkdir()
    command = [str(MNV), "mcp"]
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
    assert "run mnv ingest first" in lines[0]
    assert list(store.iterdir()) == []
