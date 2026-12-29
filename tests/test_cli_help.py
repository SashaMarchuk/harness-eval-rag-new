import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv import cli

EVERYDAY = ["demo", "doctor", "ingest", "find", "ask", "show", "mcp", "serve"]


def command_rows(output):
    return re.findall(r"^ {2,4}([a-z][\w-]*)  +", output, re.MULTILINE)


def usage_text(output):
    usage = output.split("\n\n", 1)[0]
    return " ".join(usage.split())


def test_short_help(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert command_rows(output.out) == EVERYDAY
    assert usage_text(output.out) == "usage: mnv [-h] [--config FILE] COMMAND ..."
    assert [line for line in output.out.splitlines() if "mnv help --all" in line] == [
        "Run mnv help --all to list the remaining commands."
    ]


@pytest.mark.parametrize("extra", [False, True])
def test_full_help(monkeypatch, capsys, extra):
    register = cli.register_admin_commands
    registry = {}

    def spy(commands):
        nonlocal registry
        register(commands)
        if extra:
            commands.add_parser("extra", help="extra command")
        registry = commands.choices

    monkeypatch.setattr(cli, "register_admin_commands", spy)
    assert cli.main(["--config", "missing.yaml", "help", "--all"]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert "help" in registry
    assert command_rows(output.out) == list(registry)
    for name in registry.keys() - set(EVERYDAY):
        with pytest.raises(SystemExit) as exc:
            cli.main([name, "--help"])
        assert exc.value.code == 0
        output = capsys.readouterr()
        assert usage_text(output.out).startswith(f"usage: mnv {name} ")
        assert output.err == ""


def test_hidden_operation(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "meetings"
    folder.mkdir()
    (folder / "notes.txt").write_text("Ada: Discuss billing today.\n")
    legacy = Path("index/index.json")
    legacy.parent.mkdir()
    legacy.write_bytes(b"legacy data")

    def check_page(args, app, secrets):
        with TestClient(app) as client:
            assert "billing" in client.get("/", params={"q": "billing"}).text
            assert client.get("/api/meetings/notes").status_code == 200
        return 0

    monkeypatch.setattr(cli, "_run_listener", check_page)
    assert cli.main(["index", str(folder)]) == 0
    assert cli.main(["search", "billing"]) == 0
    assert "billing" in capsys.readouterr().out
    assert cli.main(["serve"]) == 0
    assert legacy.read_bytes() == b"legacy data"


@pytest.mark.parametrize("arguments", [[], ["--all", "--unknown=synthetic\nsecret"]])
def test_help_errors(capsys, arguments):
    assert cli.main(["help", *arguments]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "mnv: error: invalid help arguments. Run mnv help --all.\n"
