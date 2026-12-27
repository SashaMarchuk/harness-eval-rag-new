"""Print a local stdio server entry without loading provider settings."""

import argparse
import json
import os
import sys
from pathlib import Path

CLIENTS = ("claude-desktop", "claude-code", "cursor", "codex", "vscode")
CHOICES = ", ".join(CLIENTS)


def register(parser: argparse.ArgumentParser) -> None:
    commands = parser.add_subparsers(dest="mcp_command")
    config = commands.add_parser("config", help="print a client configuration snippet")
    config.add_argument("--client", metavar="NAME", help=CHOICES)
    config.add_argument("--config", type=Path, metavar="FILE", default=argparse.SUPPRESS)
    config.add_argument("--debug", action="store_true", default=argparse.SUPPRESS)


def render(client: str | None, config: Path | None) -> str:
    if client is None:
        raise ValueError(f"missing --client. Choose {CHOICES}")
    if client not in CLIENTS:
        raise ValueError(f"unknown client. Choose {CHOICES}")
    selected = config if config is not None else Path(os.environ.get("MNV_CONFIG", "mnv.yaml"))
    if not selected.is_file():
        raise ValueError("configuration file not found. Create mnv.yaml or use --config FILE.")
    launcher = "mnv.exe" if os.name == "nt" else "mnv"
    command = str(Path(sys.executable).absolute().with_name(launcher))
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
