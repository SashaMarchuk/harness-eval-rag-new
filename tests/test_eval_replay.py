"""Offline replay and recording checks for the stage runner."""

import hashlib
import json
import shutil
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
    assert main(["ingest", "meeting.txt", "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()
    with duckdb.connect(str(Path("index") / STORE_FILE)) as conn:
        conn.execute("CREATE TABLE meeting_notes (meeting_id VARCHAR, summary VARCHAR)")
        conn.execute("INSERT INTO meeting_notes VALUES ('meeting', '')")
    Path("gold.jsonl").write_text('{"meeting_id":"meeting","key_points":["Friday"]}\n')
    return ["eval", "summary", "--gold", "gold.jsonl", "--replay", "cache", "--json"]


def test_summary_replay(meeting, monkeypatch, capsys):
    monkeypatch.setattr(
        role_chat.CommandProvider, "request", lambda *args: b'{"verdict":1,"reason":"yes"}'
    )
    with role_chat.replay(Path("cache"), record=True):
        judge("expressed", "Friday", [""], config=load_config())
    monkeypatch.setattr(role_chat, "OpenAIProvider", unexpected)
    monkeypatch.setattr(role_chat, "CommandProvider", unexpected)
    assert main(meeting) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["stage"] == "summary"
    assert report["metrics"]["coverage"] == 1
    assert set(report) == {"stage", "config_hash", "n", "excluded", "metrics", "rows"}
    assert report["n"] == 1
    assert report["excluded"]["coverage"] == 0


def test_summary_dry_run_and_bad_line(meeting, monkeypatch, capsys):
    monkeypatch.setattr(role_chat, "CommandProvider", unexpected)
    assert main([*meeting, "--dry-run"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["calls"]["judge"] == 1
    path = Path("gold.jsonl")
    path.write_text(path.read_text() * 2 + '{"meeting_id":"meeting","key_points":[1]}\n')
    assert main(meeting) == 1
    assert "line 3" in capsys.readouterr().err


def test_summary_compare(meeting, monkeypatch, capsys):
    shutil.copytree("index", "other")
    for name, store in (("a", "index"), ("b", "other")):
        Path(f"{name}.yaml").write_text(f"index_dir: {store}\n" + Path("mnv.yaml").read_text())
    monkeypatch.setattr(
        role_chat.CommandProvider, "request", lambda *args: b'{"verdict":1,"reason":"yes"}'
    )
    with role_chat.replay(Path("cache"), record=True):
        judge("expressed", "Friday", [""], config=load_config())
    monkeypatch.setattr(role_chat, "CommandProvider", unexpected)
    assert main([*meeting, "--compare", "a.yaml", "b.yaml"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["a"]["config_hash"] != report["b"]["config_hash"]
    assert report["difference"]["coverage"] == 0


MESSAGES = [{"role": "user", "content": "Café"}]
SCHEMA = {"type": "object", "required": ["ok"]}


def test_replay_key():
    key = role_chat.replay_key("judge", "small", MESSAGES)
    expected = '["judge","small",[{"content":"Café","role":"user"}]]'
    assert key == hashlib.sha256(expected.encode()).hexdigest()
    assert key != role_chat.replay_key("answer", "small", MESSAGES)
    assert key != role_chat.replay_key("judge", "large", MESSAGES)
    assert key != role_chat.replay_key("judge", "small", MESSAGES * 2)


@pytest.mark.parametrize("role", ["answer", "judge", "summarize", "classify"])
@pytest.mark.parametrize("provider", ["command", "openai"])
def test_record_miss_and_replay(tmp_path, monkeypatch, role, provider):
    settings = (
        "type: command, argv: [fake], output_field: data"
        if provider == "command" else "type: openai, base_url: local, model: fake"
    )
    path = tmp_path / "settings.yaml"
    path.write_text(f"models: {{{role}: {{{settings}}}}}\n")
    config = load_config(path)
    constructors, requests = [], []

    class Fake:
        def __init__(self, *args, **kwargs):
            constructors.append(role)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def request(self, messages, schema):
            requests.append(messages)
            if len(requests) == 1:
                return b"\xff" if provider == "command" else "{}"
            if provider == "command":
                return b'{"data":{"ok":true}}'
            return '{"ok":true}'

    monkeypatch.setattr(role_chat, "CommandProvider", Fake)
    monkeypatch.setattr(role_chat, "OpenAIProvider", Fake)
    monkeypatch.setattr(role_chat, "request_json", Fake.request)
    folder = tmp_path / "cache"
    model = ["fake"] if provider == "command" else "fake"
    key = role_chat.replay_key(role, model, MESSAGES)

    def call():
        return role_chat.chat_role_json(config, role, MESSAGES, SCHEMA)

    with role_chat.replay(folder), pytest.raises(ProviderError, match=f"{role} replay miss: {key}"):
        call()
    assert not constructors and not requests
    with role_chat.replay(folder, record=True):
        assert call() == {"ok": True}
        assert call() == {"ok": True}
    assert constructors == [role]
    assert len(requests) == 2
    assert "Correct the previous JSON reply" in requests[1][0]["content"]
    path = folder / "replies.jsonl"
    first, second = path.read_bytes().splitlines()
    assert json.loads(first)["key"] == key
    assert json.loads(second)["key"] == role_chat.replay_key(role, model, requests[1])
    path.write_bytes(first)
    with role_chat.replay(folder, record=True):
        assert call() == {"ok": True}
    assert constructors == [role, role]
    assert len(requests) == 3
    monkeypatch.setattr(role_chat, "OpenAIProvider", unexpected)
    monkeypatch.setattr(role_chat, "CommandProvider", unexpected)
    with role_chat.replay(folder):
        assert call() == {"ok": True}


@pytest.mark.parametrize("bad", [b"\xff", b"{", b"null", b'{"key":"x","reply":"ok"}'])
def test_invalid_records(tmp_path, bad):
    path = tmp_path / "replies.jsonl"
    entry = json.dumps({"key": "a" * 64, "reply": "one"}).encode()
    path.write_bytes(entry + b"\n" + bad)
    with pytest.raises(ProviderError, match="line 2"), role_chat.replay(tmp_path):
        pytest.fail("invalid record accepted")
    path.write_bytes(entry + b"\n" + entry.replace(b"one", b"two"))
    with pytest.raises(ProviderError, match="line 2"), role_chat.replay(tmp_path):
        pytest.fail("conflicting key accepted")


def test_invalid_unicode_does_not_corrupt_replay(tmp_path, monkeypatch):
    path = tmp_path / "settings.yaml"
    path.write_text("models: {judge: {type: openai, model: fake, base_url: http://localhost}}")
    config = load_config(path)
    replies = iter(['{"ok":true}', '{"ok":"\ud800"}'])
    monkeypatch.setattr(role_chat, "request_json", lambda *args: next(replies))
    with role_chat.replay(tmp_path, record=True):
        role_chat.chat_role_json(config, "judge", MESSAGES, SCHEMA)
        with pytest.raises(ProviderError, match="UTF-8"):
            role_chat.chat_role_json(config, "judge", MESSAGES * 2, SCHEMA)
    with role_chat.replay(tmp_path):
        assert role_chat.chat_role_json(config, "judge", MESSAGES, SCHEMA) == {"ok": True}


@pytest.mark.parametrize(("secret", "reply"), [
    ("synthetic-private-value", '{"ok":"synthetic-private-value"}'),
    ("synthetic", r'{"ok":"\u0073ynthetic","ok":true}'),
    ('test"value', r'{"ok":["test\"value"]}'),
    ("synthetic", r'{"\u0073ynthetic":true}'),
    ("synthetic", r'{"bad":"\q","value":"\u0073ynthetic"}'),
])
def test_scope_reset_and_secret_guard(tmp_path, monkeypatch, secret, reply):
    path = tmp_path / "settings.yaml"
    path.write_text(
        "models: {judge: {type: openai, model: fake, base_url: http://localhost, api_key_env: KEY}}"
    )
    monkeypatch.setenv("KEY", secret)
    config = load_config(path)
    monkeypatch.setattr(role_chat, "request_json", lambda *args: reply)
    with pytest.raises(ProviderError, match="credential"), role_chat.replay(tmp_path, record=True):
        role_chat.chat_role_json(config, "judge", MESSAGES, SCHEMA)
    assert not (tmp_path / "replies.jsonl").exists()
    monkeypatch.setattr(role_chat, "OpenAIProvider", unexpected)
    with pytest.raises(pytest.fail.Exception, match="unexpected provider"):
        role_chat.chat_role_json(config, "judge", MESSAGES, SCHEMA)
