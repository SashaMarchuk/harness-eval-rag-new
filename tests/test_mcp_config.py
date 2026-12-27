import asyncio
import json
import subprocess
import sys
from pathlib import Path

import mcp
import pytest

MNV = Path(sys.executable).with_name("mnv")


def run_cli(*args):
    return subprocess.run([str(MNV), *args], capture_output=True, text=True, timeout=30)


def test_snippet(tmp_path, monkeypatch, offline_network):
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    monkeypatch.chdir(tmp_path)
    index = tmp_path / "index"
    index.mkdir()
    Path("meeting.txt").write_text("Alex: The release is ready for testing.\n")
    run_cli("ingest", "meeting.txt", "--store", str(index / "eng")).check_returncode()
    config = tmp_path / "mnv.yaml"
    config.write_text(json.dumps({"index_dir": str(index), "collections": {"eng": {}}}))
    result = run_cli("mcp", "config", "--client", "claude-desktop")
    assert result.returncode == 0, result.stderr
    assert not result.stderr
    entry = json.loads(result.stdout)["mcpServers"]["mnv"]
    assert entry["command"] == str(MNV)
    assert entry["args"] == ["--config", str(config), "mcp"]
    monkeypatch.chdir(index)

    async def discover():
        async with mcp.Client(mcp.StdioServerParameters(**entry)) as client:
            tools = await client.list_tools()
            assert {tool.name for tool in tools.tools} == {"describe", "search", "get"}
            response = await client.call_tool("describe", {})
            collection = json.loads(response.content[0].text)["collections"][0]
            assert collection["name"] == "eng"
            assert collection["meeting_count"] == 1

    asyncio.run(asyncio.wait_for(discover(), timeout=30))


@pytest.mark.parametrize("debug", [False, True])
def test_unknown_client(debug):
    args = ["mcp", "config", "--client", "unknown"]
    result = run_cli(*args, *(["--debug"] if debug else []))
    assert result.returncode == 1
    assert not result.stdout
    assert result.stderr.splitlines()[0] == (
        "mnv: error: unknown client. Choose claude-desktop, claude-code, cursor, codex, vscode"
    )
    assert ("Traceback" in result.stderr) == debug
    if not debug:
        assert len(result.stderr.splitlines()) == 1
