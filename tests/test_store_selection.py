"""Store selection at CLI entry points, with only the expected store populated."""

import asyncio
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv import cli, mcp_server
from mnv.store import ingest

ROOT = Path(__file__).resolve().parents[1]
MEETING = "2026-11-03-weekly-sync"
GOLD = {"qid": "one", "query": "billing", "relevant": [{"meeting_id": MEETING, "first": 4, "last": 4}]}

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
    ("mcp", (), ("--store", "--index-dir")),
    ("doctor --offline", (), ()),
    ("serve", (), ()),
]

ROWS = [
    (command, args, setting, option, expected)
    for command, args, options in COMMANDS
    for setting, option, expected in [
        (None, None, "index"),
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
    if command in ("index data", "ingest data"):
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
def test_collection_writer_guidance(tmp_path, monkeypatch, capsys, command):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("index_dir: archive\ncollections: {sales: {}}\n")
    assert cli.main([command, str(ROOT / "data")]) == 0
    out, err = capsys.readouterr()
    assert "archive/layers.duckdb" in out
    assert sum("mnv build" in line and "mnv find --store archive" in line for line in err.splitlines()) == 1
    assert not Path("archive/sales").exists()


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


@pytest.mark.parametrize("command", ["build", "enrich"])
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
