"""STO-004 publication with live readers."""

import asyncio
import json
import subprocess
import sys
from contextlib import closing, nullcontext
from pathlib import Path

import duckdb
import mcp
import pytest
from fastapi.testclient import TestClient

from mnv import build
from mnv.api import create_app
from mnv.cli import main
from mnv.config import load_config
from mnv.mcp_server import create_server
from mnv.store import open_store_reader, store_file


@pytest.fixture
def store(tmp_path, monkeypatch, offline_network):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    Path("mnv.yaml").write_text("models: {embed: {type: hash}}\nindex_dir: index\n")
    source = tmp_path / "source"
    source.mkdir()
    (source / "target.txt").write_text("# Target\nAda: zanzibarquartz\n")
    (source / "survivor.txt").write_text("# Survivor\nAda: lighthouse\n")
    assert main(["ingest", str(source)]) == 0
    return tmp_path / "index"


def _remove(store):
    return ["remove", "target", "--store", str(store), "--yes"]


def _ids(connection):
    return connection.execute("SELECT meeting_id FROM meetings ORDER BY meeting_id").fetchall()


async def _publish(store):
    return await asyncio.to_thread(
        subprocess.run,
        [str(Path(sys.executable).with_name("mnv")), *_remove(store)],
        capture_output=True, text=True, check=False,
    )


async def _check_clients(http, client, present):
    for prefix in ("", "/api"):
        response, survivor = await asyncio.gather(
            asyncio.to_thread(http.get, f"{prefix}/meetings/target"),
            asyncio.to_thread(http.get, f"{prefix}/meetings/survivor"),
        )
        assert response.status_code == (200 if present else 404)
        assert survivor.status_code == 200
        search = http.get("/api/search" if prefix else "/", params={"q": "zanzibarquartz"})
        assert search.status_code == 200
        assert ("target" in search.text) == present
        assert "survivor" in search.text
    result = await client.call_tool(
        "run_query", {"sql": "SELECT meeting_id FROM meetings ORDER BY meeting_id"}
    )
    assert not result.is_error
    assert json.loads(result.content[0].text)["rows"] == (
        [["survivor"], ["target"]] if present else [["survivor"]]
    )
    result = await client.call_tool("search", {"query": "zanzibarquartz", "types": ["utterance"]})
    assert not result.is_error
    ids = {hit["meeting_id"] for hit in json.loads(result.content[0].text)["results"]}
    assert ids == ({"target", "survivor"} if present else {"survivor"})


@pytest.mark.anyio
@pytest.mark.parametrize("overlap", [False, True])
async def test_live_readers(store, overlap):
    app = create_app(store, config=load_config())
    server = create_server(store)
    with TestClient(app) as http:
        async with mcp.Client(server) as client:
            await _check_clients(http, client, True)
            # DuckDB shares the underlying database across same-process connections.
            # A snapshot held across publication remains valid until its request ends.
            previous = closing(open_store_reader(store, guarded=True)) if overlap else nullcontext()
            with previous as old:
                result = await _publish(store)
                if old is not None:
                    assert _ids(old) == [("survivor",), ("target",)]
                    if result.returncode == 0:
                        await _check_clients(http, client, False)
                        with closing(open_store_reader(store, guarded=True)) as fresh:
                            assert fresh.execute(
                                "SELECT current_setting('enable_external_access'), "
                                "current_setting('lock_configuration')"
                            ).fetchone() == (False, True)
                            with pytest.raises(duckdb.Error, match="read-only"):
                                fresh.execute("DELETE FROM meetings")
            if overlap and sys.platform == "win32" and result.returncode == 1:
                assert len(result.stderr.splitlines()) == 1
                await _check_clients(http, client, True)
                result = await _publish(store)
            assert result.returncode == 0, result.stderr
            await _check_clients(http, client, False)


def test_refused_swap(store, monkeypatch, capsys):
    path = store_file(store)
    original = path.read_bytes()
    capsys.readouterr()
    replace = build.os.replace

    def deny(source, destination):
        if Path(destination) == path:
            raise PermissionError(13, "store is open")
        return replace(source, destination)

    with monkeypatch.context() as patch:
        patch.setattr(build.os, "replace", deny)
        assert main(_remove(store)) == 1
    diagnostic = capsys.readouterr().err.splitlines()
    assert len(diagnostic) == 1
    assert "store is open" in diagnostic[0]
    assert path.read_bytes() == original
    with duckdb.connect(str(path), read_only=True) as reader:
        assert _ids(reader) == [("survivor",), ("target",)]
    assert main(_remove(store)) == 0
    with duckdb.connect(str(path), read_only=True) as reader:
        assert _ids(reader) == [("survivor",)]
