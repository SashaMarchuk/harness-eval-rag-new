import importlib.util
import inspect
import socket
import subprocess
import sys

import httpx
import pytest
import yaml

from mnv.config import load_config

MESSAGES = [{"role": "user", "content": "Summarize the meeting."}]


def _configured_role(tmp_path, **options):
    values = {"type": "openai", "base_url": "http://127.0.0.1:11434/v1", "model": "tiny"}
    values.update(options)
    path = tmp_path / "mnv.yaml"
    path.write_text(yaml.safe_dump({"models": {"summarize": values}}), encoding="utf-8")
    return load_config(path, environ={}).models["summarize"]


def _reply(content="Done"):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


@pytest.mark.parametrize("hosted", [False, True], ids=["local", "hosted"])
def test_chat_uses_configured_path_model_and_optional_auth(
    tmp_path, openai_transport, monkeypatch, hosted
):
    # Keep the RED test collectable before any provider module exists.
    assert importlib.util.find_spec("mnv.providers"), "configured chat has no HTTP provider"
    from mnv.providers import OpenAIProvider

    if hosted:
        role = _configured_role(
            tmp_path,
            base_url="https://model.example.test/api/v1/",
            model="hosted-model",
            api_key_env="TEST_CHAT_KEY",
        )
        expected_path = "/api/v1/chat/completions"
        expected_model = "hosted-model"
    else:
        role = _configured_role(tmp_path)
        expected_path = "/v1/chat/completions"
        expected_model = "tiny"

    def respond(request):
        if hosted:
            assert request.headers.get("Authorization") == "Bearer synthetic-local-test-key"
        return _reply("The team agreed to ship on Tuesday.")

    fake = openai_transport(respond)
    with OpenAIProvider("summarize", role, transport=fake.transport) as provider:
        if hosted:
            monkeypatch.setenv("TEST_CHAT_KEY", "synthetic-local-test-key")
        assert provider.chat(MESSAGES) == "The team agreed to ship on Tuesday."

    (request,) = fake.requests
    assert request["path"] == expected_path
    assert request["method"] == "POST"
    assert request["body"] == {"model": expected_model, "messages": MESSAGES}
    assert request["authorized"] is hosted


def _probe_blocked_network():
    probes = (
        lambda: socket.socket(socket.AF_INET),
        lambda: socket.socket(socket.AF_INET6),
        lambda: socket.create_connection(("127.0.0.1", 9)),
        lambda: socket.create_connection(("::1", 9)),
        lambda: socket.create_connection(("192.0.2.1", 9)),
        lambda: socket.create_connection(("2001:db8::1", 9)),
        lambda: socket.getaddrinfo("service.example.test", 443),
        lambda: socket.gethostbyname("service.example.test"),
    )
    for probe in probes:
        try:
            probe()
        except PermissionError as error:
            assert str(error) == "network disabled in provider tests"
        else:
            raise AssertionError("IP or DNS probe was allowed")

    first, second = socket.socketpair()
    with first, second:
        first.sendall(b"ready")
        assert second.recv(5) == b"ready"


def test_chat_network_is_blocked_in_test_and_child(offline_network):
    _probe_blocked_network()
    result = subprocess.run(
        [sys.executable, "-c", "import socket\n" + inspect.getsource(_probe_blocked_network)
         + "\n_probe_blocked_network()"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0, result.stderr
