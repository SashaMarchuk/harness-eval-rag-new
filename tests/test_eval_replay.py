"""Offline replay and recording checks for the stage runner."""

import hashlib
import json
from pathlib import Path

import duckdb
import pytest

from mnv import role_chat
from mnv.cli import main
from mnv.config import load_config
from mnv.providers import ProviderError
from mnv.role_contracts import judge
from mnv.store import STORE_FILE


def unexpected(*args, **kwargs):
    pytest.fail("unexpected provider construction")


@pytest.fixture
def meeting(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}, judge: {type: command, argv: [scripted]}}\n"
    )
    Path("meeting.txt").write_text("Ship on Friday.\n")
    assert main(["ingest", "meeting.txt", "--embedder", "hash"]) == 0
    capsys.readouterr()
    with duckdb.connect(str(Path("index") / STORE_FILE)) as conn:
        conn.execute("CREATE TABLE meeting_notes (meeting_id VARCHAR, summary VARCHAR)")
        conn.execute("INSERT INTO meeting_notes VALUES ('meeting', '')")
    Path("gold.jsonl").write_text('{"meeting_id":"meeting","key_points":["Friday"]}\n')
    return ["eval", "summary", "--gold", "gold.jsonl", "--replay", "cache", "--json"]


def test_summary_replay(meeting, monkeypatch, capsys):
    monkeypatch.setattr(role_chat.CommandProvider, "request", lambda *args: b'{"verdict":1,"reason":"yes"}')
    with role_chat.replay(Path("cache"), record=True):
        judge("expressed", "Friday", [""], config=load_config())
    monkeypatch.setattr(role_chat, "OpenAIProvider", unexpected)
    monkeypatch.setattr(role_chat, "CommandProvider", unexpected)
    assert main(meeting) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["stage"] == "summary"
    assert report["metrics"]["coverage"] == 1
