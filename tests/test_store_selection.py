"""Store selection at CLI entry points, with only the expected store populated."""

import asyncio
import json
import os
import shlex
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_http_server import call, initialize

from mnv import cli, mcp_server
from mnv.config import load_config
from mnv.find import store_directory
from mnv.store import ingest

ROOT = Path(__file__).resolve().parents[1]
MEETING = "2026-11-03-weekly-sync"
GOLD = {"qid": "one", "query": "billing", "relevant": [{"meeting_id": MEETING, "first": 4, "last": 4}]}


def test_cross_directory_store(tmp_path):
    source, query = tmp_path / "source", tmp_path / "query"
    source.mkdir()
    query.mkdir()
    home = Path(os.environ["MNV_HOME"])
    assert not home.exists()
    mnv = Path(sys.executable).with_name("mnv")
    result = subprocess.run(
        [mnv, "ingest", ROOT / "data"], cwd=source, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[-1] == f"saved: {(home / 'layers.duckdb').as_posix()}"
    if os.name == "posix":
        assert stat.S_IMODE(home.stat().st_mode) == 0o700
    result = subprocess.run(
        [mnv, "find", "charged twice"], cwd=query, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert MEETING in result.stdout
    assert not (source / "index").exists()
    assert not (query / "index").exists()


def test_existing_project_store(tmp_path):
    home = Path(os.environ["MNV_HOME"])
    ingest(ROOT / "data", tmp_path / "index", "hash")
    result = subprocess.run(
        [Path(sys.executable).with_name("mnv"), "find", "status"],
        cwd=tmp_path, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert MEETING in result.stdout
    assert not home.exists()


def test_store_precedence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    home = Path(os.environ["MNV_HOME"])
    project = Path("index")
    project.mkdir()
    assert store_directory(load_config()) == home
    assert not home.exists()
    (project / "layers.duckdb").touch()
    assert store_directory(load_config()) == project
    Path("mnv.yaml").write_text("index_dir: configured\n")
    assert store_directory(load_config()) == Path("configured")
    assert store_directory(load_config(), Path("option")) == Path("option")
    monkeypatch.setenv("MNV_INDEX_DIR", "index")
    (project / "layers.duckdb").unlink()
    assert store_directory(load_config()) == project
    assert not home.exists()
    assert not Path("configured").exists()
    assert not Path("option").exists()


@pytest.mark.parametrize(("platform", "variables", "expected"), [
    ("darwin", True, "home/Library/Application Support/mnv"),
    ("win32", True, "local/mnv"),
    ("win32", False, "home/AppData/Local/mnv"),
    ("linux", True, "xdg/mnv"),
    ("linux", False, "home/.local/share/mnv"),
])
def test_platform_store(tmp_path, monkeypatch, platform, variables, expected):
    monkeypatch.chdir(tmp_path)
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path / "home"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local") if variables else "")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg") if variables else "")
    monkeypatch.delenv("MNV_HOME")
    config = load_config()
    monkeypatch.setattr(sys, "platform", platform)
    assert store_directory(config) == tmp_path / expected
    assert not (tmp_path / expected).exists()


# Command, arguments, supported directory options. Each combination is a separate test.
COMMANDS = [
    ("index data", (), ()),
    ("ingest data", (), ("--store",)),
    ("search billing", (), ()),
    ("semantic billing", (), ("--store",)),
    ("find billing", (), ("--store", "--index-dir")),
    ("show", (MEETING,), ("--store", "--index-dir")),
    ("ask billing", ("--json",), ("--store",)),
    ("eval", ("--file", str(ROOT / "tests/eval/retrieval.json")), ("--store",)),
    ("eval retrieval", ("--gold", "gold.jsonl"), ("--store",)),
    *[
        (f"eval {stage}", ("--gold", str(ROOT / f"tests/eval/{stage}-gold.jsonl"), "--dry-run"), ("--store",))
        for stage in ("answer", "summary", "extraction")
    ],
    ("mcp", (), ("--store", "--index-dir")),
    ("doctor --offline", (), ()),
    ("serve", (), ()),
]

ROWS = [
    (command, args, setting, option, expected)
    for command, args, options in COMMANDS
    for setting, option, expected in [
        (None, None, "mnv-home"),
        ("project", None, "project"),
        *(("project", flag, "override") for flag in options),
    ]
]


@pytest.mark.parametrize("command,args,setting,option,expected", ROWS)
def test_store_selection(tmp_path, monkeypatch, capsys, command, args, setting, option, expected):
    monkeypatch.chdir(tmp_path)
    if setting:
        Path("mnv.yaml").write_text(f"index_dir: {setting}\n")
    argv = [*command.split(), *args]
    if option:
        argv.extend([option, "override"])
    if command == "eval summary":
        Path("launch.txt").write_text("Ada: Review the budget.\n")
        ingest(Path("launch.txt"), Path(expected), "hash")
    elif command in ("index data", "ingest data"):
        Path("data").symlink_to(ROOT / "data", target_is_directory=True)
    else:
        ingest(ROOT / "data", Path(expected), "hash")
    if command == "eval retrieval":
        Path("gold.jsonl").write_text(json.dumps(GOLD) + "\n")

    def check_mcp(server, transport):
        result = asyncio.run(server.call_tool("describe", {}))
        assert expected in str(result)
        assert ("run_query" in {tool.name for tool in asyncio.run(server.list_tools())}) == (option == "--store")

    def check_page(args, app, secrets):
        client = TestClient(app)
        for route in ("/", "/api/search"):
            response = client.get(route, params={"q": "billing"})
            assert response.status_code == 200
            assert MEETING in response.text
        return 0

    monkeypatch.setattr(mcp_server.MCPServer, "run", check_mcp)
    monkeypatch.setattr(cli, "_run_listener", check_page)
    status = cli.main(argv)
    output = capsys.readouterr()
    if command == "ask billing":
        assert "answer" in output.err and "no collections" not in output.err
    else:
        assert status == 0, output.err
    assert list(tmp_path.glob("*/layers.duckdb")) == [tmp_path / expected / "layers.duckdb"]


@pytest.mark.parametrize("command", ["index", "ingest"])
@pytest.mark.parametrize("directory", ["archive", "team notes"])
def test_collection_writer_guidance(tmp_path, monkeypatch, capsys, command, directory):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(f"index_dir: {directory}\ncollections: {{sales: {{}}}}\n")
    assert cli.main([command, str(ROOT / "data")]) == 0
    out, err = capsys.readouterr()
    assert f"{directory}/layers.duckdb" in out
    notices = [line for line in err.splitlines() if "mnv build" in line]
    assert len(notices) == 1
    assert shlex.split(notices[0].split(" with ")[-1]) == ["mnv", "find", "--store", directory]
    assert not Path(directory, "sales").exists()


@pytest.mark.parametrize("locations", [("index",), ("archive",), ("archive", "index")])
def test_legacy_notice_once(tmp_path, monkeypatch, capsys, locations):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("index_dir: archive\n")
    ingest(ROOT / "data", Path("archive"), "hash")
    for folder in locations:
        Path(folder).mkdir(exist_ok=True)
        Path(folder, "index.json").write_bytes(b"legacy")
    assert cli.main(["doctor", "--offline"]) == 0
    assert capsys.readouterr().out.count("index.json can be deleted") == 1


@pytest.mark.parametrize("command", ["build", "enrich", "server"])
@pytest.mark.parametrize("setting,expected", [(None, "index"), ("project", "project")])
def test_collection_root(tmp_path, monkeypatch, capsys, command, setting, expected):
    monkeypatch.chdir(tmp_path)
    config = "sources: {team: {type: folder, path: notes}}\ncollections: {team: {}}\n"
    config += "routing: {rules: [{folder: team/, collection: team}]}\n"
    config += "models: {summarize: {type: command, argv: [unused]}}\n"
    if setting:
        config += f"index_dir: {setting}\n"
    Path("mnv.yaml").write_text(config)
    Path("notes/team").mkdir(parents=True)
    Path("notes/team/meeting.txt").write_text("Sam: Review the budget.\n")
    assert cli.main(["sync"]) == 0
    assert cli.main(["build"]) == 0
    assert Path(expected, "team/layers.duckdb").is_file()
    if command == "server":
        assert cli.main(["users", "add", "alex", "--admin"]) == 0
        capsys.readouterr()
        assert cli.main(["keys", "create", "--user", "alex"]) == 0
        key = capsys.readouterr().out.strip()

        def check_server(args, app, secrets, **options):
            with TestClient(app, base_url="http://localhost:8765") as client:
                headers = initialize(client, key)
                result = call(client, headers, "describe")
                assert result["collections"][0]["meeting_count"] == 1
            return 0

        monkeypatch.setattr(cli, "_run_listener", check_server)
        assert cli.main(["server"]) == 0
    if command == "enrich":
        capsys.readouterr()
        assert cli.main(["enrich", "--dry-run"]) == 0
        assert "Planned 0 calls" not in capsys.readouterr().out


@pytest.mark.parametrize("writer", ["index", "ingest"])
def test_configured_writes_reach_every_reader(tmp_path, monkeypatch, capsys, writer):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("index_dir: meetings\n")
    Path("old.txt").write_text("Sam: Prior discussion.\n")
    ingest(Path("old.txt"), Path("meetings"), "hash")
    assert cli.main([writer, str(ROOT / "data")]) == 0
    assert "meetings/layers.duckdb" in capsys.readouterr().out
    for command in ("find", "search"):
        assert cli.main([command, "charged twice"]) == 0
        assert MEETING in capsys.readouterr().out
    client = TestClient(cli.create_app())
    for route in ("/", "/api/search"):
        response = client.get(route, params={"q": "charged twice"})
        assert response.status_code == 200
        assert MEETING in response.text
    assert cli.main(["doctor", "--offline"]) == 0
    assert "ok MCP server" in capsys.readouterr().out
    assert not Path("index").exists()
