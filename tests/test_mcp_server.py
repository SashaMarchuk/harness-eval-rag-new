import asyncio
import os
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

import pytest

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


def test_factory_initializes(populated_store: Path):
    assert find_spec("mnv.mcp_server") is not None, "mnv.mcp_server must be importable"

    import mcp
    from mcp.types import ListToolsResult

    from mnv.mcp_server import create_server

    async def discover():
        async with mcp.Client(create_server(populated_store)) as client:
            return await client.list_tools()

    assert isinstance(asyncio.run(discover()), ListToolsResult)
