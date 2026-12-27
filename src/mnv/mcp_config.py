"""Print a local stdio server entry without loading provider settings."""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from mnv.config import diagnostic_values, redact_diagnostic
from mnv.diagnostics import trace_frames

CLIENTS = ("claude-desktop", "claude-code", "cursor", "codex", "vscode")
CHOICES = ", ".join(CLIENTS)


def register(parser: argparse.ArgumentParser) -> None:
    commands = parser.add_subparsers(dest="mcp_command")
    config = commands.add_parser("config", help="print a client configuration snippet")
    config.add_argument("--client", metavar="NAME", help=CHOICES)
    config.add_argument("--config", type=Path, metavar="FILE", default=argparse.SUPPRESS)
    config.add_argument("--debug", action="store_true", default=argparse.SUPPRESS)


def _launcher_path() -> str:
    # Console scripts can live outside the interpreter directory, notably
    # with user installs and Windows Scripts directories.
    launcher = "mnv.exe" if os.name == "nt" else "mnv"
    if sys.argv and Path(sys.argv[0]).name.lower() in {"mnv", launcher}:
        invoked = shutil.which(sys.argv[0])
        if invoked:
            return str(Path(invoked).absolute())

    # A direct Python caller may not have invoked the console script.
    installed = shutil.which(str(Path(sys.executable).with_name(launcher))) or shutil.which(launcher)
    if installed:
        return str(Path(installed).absolute())
    raise ValueError("mnv executable not found. Install mnv and run the installed command.")


def render(client: str | None, config: Path | None) -> str:
    if client is None:
        raise ValueError(f"missing --client. Choose {CHOICES}")
    if client not in CLIENTS:
        raise ValueError(f"unknown client. Choose {CHOICES}")
    selected = config if config is not None else Path(os.environ.get("MNV_CONFIG", "mnv.yaml"))
    if not selected.is_file():
        raise ValueError("configuration file not found. Create mnv.yaml or use --config FILE.")
    command = _launcher_path()
    args = ["--config", str(selected.absolute()), "mcp"]
    if client == "codex":
        # JSON string escapes also work in TOML basic strings. Keep Unicode literal.
        return (
            "[mcp_servers.mnv]\n"
            f"command = {json.dumps(command, ensure_ascii=False)}\n"
            f"args = {json.dumps(args, ensure_ascii=False)}"
        ).replace("\x7f", r"\u007f")

    entry = {"command": command, "args": args}
    if client == "vscode":
        return json.dumps({"servers": {"mnv": {"type": "stdio", **entry}}}, indent=2)
    return json.dumps({"mcpServers": {"mnv": entry}}, indent=2)


def report_error(message: str, debug: bool, path: Path | None) -> int:
    # Only fixed messages and frame locations are safe before configuration loads.
    print(f"mnv: error: {message}", file=sys.stderr)
    if debug:
        print("Traceback (most recent call last):", file=sys.stderr)
        secrets = diagnostic_values(path)
        for line in trace_frames(sys.exc_info()[2], lambda value: redact_diagnostic(value, secrets), secrets):
            print(line, file=sys.stderr)
        print(message, file=sys.stderr)
    return 1
