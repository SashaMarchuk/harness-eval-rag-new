"""Append CLI mutation metadata to the local audit stream (ACC-005)."""

import json
from pathlib import Path


def audit_change(data_dir: Path, command: str, target: str) -> None:
    record = {"actor": "cli", "command": command, "target": target}
    with (data_dir / "audit.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record) + "\n")
