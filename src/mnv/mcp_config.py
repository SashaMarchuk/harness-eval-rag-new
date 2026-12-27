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


def render(client: str, config: Path | None) -> str:
    if client not in CLIENTS:
        raise ValueError(f"unknown client. Choose {CHOICES}")
    selected = config if config is not None else Path(os.environ.get("MNV_CONFIG", "mnv.yaml"))
    command = str(Path(sys.executable).absolute().with_name("mnv"))
    args = ["--config", str(selected.absolute()), "mcp"]
    entry = {"command": command, "args": args}
    return json.dumps({"mcpServers": {"mnv": entry}}, indent=2)
