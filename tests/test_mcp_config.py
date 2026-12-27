import asyncio
import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import mcp
import pytest

MNV = Path(sys.executable).with_name("mnv.exe" if os.name == "nt" else "mnv")


def run_cli(*args):
    return subprocess.run(
        [str(MNV), *args], capture_output=True, encoding="utf-8", timeout=30, check=False
    )


@pytest.mark.parametrize("client", ["claude-desktop", "claude-code", "cursor", "codex", "vscode"])
@pytest.mark.parametrize("explicit", [False, True])
def test_snippet(tmp_path, monkeypatch, offline_network, client, explicit):
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    monkeypatch.setenv("PYTHONUTF8", "1")
    monkeypatch.chdir(tmp_path)
    index = tmp_path / "index"
    index.mkdir()
    Path("meeting.txt").write_text("Alex: The release is ready for testing.\n")
    run_cli("ingest", "meeting.txt", "--store", str(index / "eng")).check_returncode()
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-credential-marker")
    args = ["mcp", "config", "--client", client]
    config = tmp_path / "mnv.yaml"
    if explicit:
        monkeypatch.setenv("MNV_CONFIG", "unused.yaml")
        config = tmp_path / ("team café.yaml" if os.name == "nt" else r'team "notes" \ café.yaml')
        args.extend(["--config", config.name])
    config.write_text(json.dumps({"index_dir": str(index), "collections": {"eng": {}}}))
    result = run_cli(*args)
    assert result.returncode == 0, result.stderr
    assert not result.stderr
    assert "synthetic-credential-marker" not in result.stdout
    if client == "codex":
        entry = tomllib.loads(result.stdout)["mcp_servers"]["mnv"]
    elif client == "vscode":
        entry = json.loads(result.stdout)["servers"]["mnv"]
        assert entry.pop("type") == "stdio"
    else:
        entry = json.loads(result.stdout)["mcpServers"]["mnv"]
    assert entry["command"] == str(MNV)
    assert entry["args"] == ["--config", str(config), "mcp"]
    monkeypatch.chdir(index)

    async def initialize_and_list_tools():
        methods = []
        async with mcp.stdio_client(mcp.StdioServerParameters(**entry)) as (reader, writer):
            send = writer.send

            async def record_and_send(message):
                methods.append(message.message.method)
                await send(message)

            monkeypatch.setattr(writer, "send", record_and_send)
            async with mcp.ClientSession(reader, writer) as session:
                initialized = await session.initialize()
                assert initialized.capabilities.tools is not None
                tools = await session.list_tools()
                assert methods == ["initialize", "notifications/initialized", "tools/list"]
                assert {tool.name for tool in tools.tools} == {"describe", "search", "get"}
                response = await session.call_tool("describe", {})
                collection = json.loads(response.content[0].text)["collections"][0]
                assert collection["name"] == "eng"
                assert collection["meeting_count"] == 1

    asyncio.run(asyncio.wait_for(initialize_and_list_tools(), timeout=30))


def test_launcher_outside_interpreter_directory(tmp_path):
    scripts = tmp_path / "user scripts"
    scripts.mkdir()
    launcher = scripts / MNV.name
    shutil.copy2(MNV, launcher)
    config = tmp_path / "mnv.yaml"
    config.write_text("{}")
    result = subprocess.run(
        [str(launcher), "mcp", "config", "--client", "cursor", "--config", str(config)],
        capture_output=True, encoding="utf-8", timeout=30, check=True,
    )
    entry = json.loads(result.stdout)["mcpServers"]["mnv"]
    assert entry["command"] == str(launcher)
    assert entry["args"] == ["--config", str(config), "mcp"]


def test_environment_and_root_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_CONFIG", "env.yaml")
    for root, name in [([], "env.yaml"), (["--config", "root.yaml"], "root.yaml")]:
        (tmp_path / name).write_text("{}")
        result = run_cli(*root, "mcp", "config", "--client", "cursor")
        result.check_returncode()
        entry = json.loads(result.stdout)["mcpServers"]["mnv"]
        assert entry["args"] == ["--config", str(tmp_path / name), "mcp"]


def test_missing_default_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    result = run_cli("mcp", "config", "--client", "cursor")
    assert result.returncode == 1
    assert not result.stdout
    assert result.stderr == (
        "mnv: error: configuration file not found. Create mnv.yaml or use --config FILE.\n"
    )


CHOICES = "Choose claude-desktop, claude-code, cursor, codex, vscode"
USAGE = "invalid options. Use mnv mcp config --client NAME [--config FILE]."


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ([], "missing --client."),
        (["--client", "unknown"], "unknown client."),
        (["--client"], USAGE),
        (["--client", "cursor", "--config"], USAGE),
    ],
)
def test_bad_input(args, message):
    result = run_cli("mcp", "config", *args)
    assert result.returncode == 1
    assert not result.stdout
    assert result.stderr == f"mnv: error: {message} {CHOICES}\n"


@pytest.mark.parametrize("debug", [True, False])
def test_debug(debug):
    marker = "synthetic-credential-marker"
    args = ["mcp", "config", "--client", marker]
    result = run_cli("--debug", *args) if debug else run_cli(*args, "--debug")
    assert result.returncode == 1
    assert not result.stdout
    assert result.stderr.splitlines()[0] == f"mnv: error: unknown client. {CHOICES}"
    assert "Traceback" in result.stderr
    assert marker not in result.stderr
