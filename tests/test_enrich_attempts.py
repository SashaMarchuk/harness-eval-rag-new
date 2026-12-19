"""Account for actual summarize attempts, including retries and JSON negotiation."""

import json
import sys

import httpx
import pytest
import yaml
from test_openai_json import MESSAGES, RESULT, SCHEMA, _reply

from mnv import role_chat
from mnv.config import load_config
from mnv.providers import OpenAIProvider, ProviderError
from mnv.role_chat import chat_role_json


class Refused(Exception):
    pass


def openai_config(tmp_path, model):
    path = tmp_path / "mnv.yaml"
    path.write_text(yaml.safe_dump({"models": {"summarize": {
        "type": "openai", "base_url": "https://model.example.test/v1",
        "model": model, "max_retries": 1,
    }}}))
    return load_config(path, environ={})


def test_http_counts_retries_fallbacks_and_correction(tmp_path, openai_transport, monkeypatch):
    fake = openai_transport(httpx.Response(429), httpx.Response(400),
                            httpx.Response(400), _reply("{}"), _reply())
    delays = []

    def provider(*args, **kwargs):
        return OpenAIProvider(*args, **kwargs, sleep=delays.append)

    monkeypatch.setattr(role_chat, "OpenAIProvider", provider)
    charged = []
    config = openai_config(tmp_path, "attempt-count")
    assert chat_role_json(config, "summarize", MESSAGES, SCHEMA,
                         transport=fake.transport, before_attempt=charged.append) == RESULT
    assert delays == [1]
    assert len(charged) == len(fake.requests) == 5
    assert charged == [request["body"]["messages"][-1]["content"] for request in fake.requests]
    assert charged[0] == charged[1] == MESSAGES[0]["content"]
    assert "matching this schema" in charged[2] and charged[2] == charged[3]
    assert "Correct the previous JSON reply" in charged[4]


@pytest.mark.parametrize("status, attempts", [(429, 2), (402, 1)])
def test_http_final_status_is_typed(tmp_path, openai_transport, monkeypatch, status, attempts):
    fake = openai_transport(*(httpx.Response(status) for _ in range(attempts)))
    monkeypatch.setattr(role_chat, "OpenAIProvider",
                        lambda *args, **kwargs: OpenAIProvider(*args, **kwargs, sleep=lambda _: None))
    charged = []
    with pytest.raises(ProviderError) as error:
        chat_role_json(openai_config(tmp_path, f"status-{status}"), "summarize", MESSAGES, SCHEMA,
                       transport=fake.transport, before_attempt=charged.append)
    assert error.value.status_code == status
    assert len(charged) == len(fake.requests) == attempts


def test_http_refuses_retry_before_send(tmp_path, openai_transport, monkeypatch):
    fake = openai_transport(httpx.Response(400))
    charged = []

    def charge(prompt):
        if charged:
            raise Refused
        charged.append(prompt)

    with pytest.raises(Refused):
        chat_role_json(openai_config(tmp_path, "refusal"), "summarize", MESSAGES, SCHEMA,
                       transport=fake.transport, before_attempt=charge)
    assert len(fake.requests) == len(charged) == 1


def command_config(tmp_path, replies):
    script = tmp_path / "fake.py"
    log = tmp_path / "prompts.json"
    script.write_text("""
import json
import sys
from pathlib import Path
path = Path(sys.argv[1])
prompts = json.loads(path.read_text()) if path.exists() else []
reply = json.loads(sys.argv[2])[len(prompts)]
prompts.append(sys.stdin.read())
path.write_text(json.dumps(prompts))
if isinstance(reply, int):
    sys.exit(reply)
print(json.dumps(reply))
""")
    config = tmp_path / "mnv.yaml"
    config.write_text(yaml.safe_dump({"models": {"summarize": {"type": "command",
        "argv": [sys.executable, str(script), str(log), json.dumps(replies)]}}}))
    return load_config(config, environ={}), log


def test_command_attempts_match_stdin(tmp_path, offline_network):
    config, log = command_config(tmp_path, [{}, RESULT])
    charged = []
    assert chat_role_json(config, "summarize", MESSAGES, SCHEMA,
                         before_attempt=charged.append) == RESULT
    assert charged == json.loads(log.read_text())
    assert len(charged) == 2
    assert "matching this schema" in charged[0]
    assert "Correct the previous JSON reply" in charged[1]


def test_command_refusal_and_typed_exit(tmp_path, offline_network):
    config, log = command_config(tmp_path, [75])

    def refuse(_prompt):
        raise Refused

    with pytest.raises(Refused):
        chat_role_json(config, "summarize", MESSAGES, SCHEMA, before_attempt=refuse)
    assert not log.exists()
    charged = []
    with pytest.raises(ProviderError) as error:
        chat_role_json(config, "summarize", MESSAGES, SCHEMA, before_attempt=charged.append)
    assert error.value.exit_code == 75
    assert charged == json.loads(log.read_text())
    assert len(charged) == 1
