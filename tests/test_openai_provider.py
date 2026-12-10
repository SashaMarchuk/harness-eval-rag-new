import inspect
import socket
import subprocess
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from email.utils import formatdate
from threading import Barrier, Event, Lock

import httpx
import pytest
import yaml

from mnv.config import RoleConfig, load_config
from mnv.providers import OpenAIProvider, ProviderError

MESSAGES = [{"role": "user", "content": "Summarize the meeting."}]
SEVEN_SECOND_TIMEOUT = {"connect": 7, "read": 7, "write": 7, "pool": 7}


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


@pytest.mark.parametrize(
    ("field", "value"),
    [("base_url", "relative"), ("base_url", "https://user:password@server.test"), ("model", "")],
)
def test_chat_rejects_bad_configuration_before_http(openai_transport, field, value):
    role = RoleConfig("openai", {"base_url": "https://server.test/v1", "model": "test"})
    role.options[field] = value
    fake = openai_transport()
    with pytest.raises(ProviderError, match=f"invalid {field}"):
        OpenAIProvider("summarize", role, transport=fake.transport)
    assert fake.requests == []


def test_chat_context_closes_transport(tmp_path, openai_transport, monkeypatch):
    fake = openai_transport(_reply())
    closed = []
    monkeypatch.setattr(fake.transport, "close", lambda: closed.append(True))
    with OpenAIProvider(
        "summarize", _configured_role(tmp_path), transport=fake.transport
    ) as provider:
        assert provider.chat(MESSAGES) == "Done"
    assert closed == [True]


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


def test_chat_honors_retry_after_and_httpx_timeout(tmp_path, openai_transport):
    fake = openai_transport(httpx.Response(429, headers={"Retry-After": "1"}), _reply())
    role = _configured_role(tmp_path, timeout_s=7, max_retries=3)
    with OpenAIProvider("summarize", role, transport=fake.transport) as provider:
        try:
            result = provider.chat(MESSAGES)
        except ProviderError as error:
            result = str(error)
        assert result == "Done"
    first, second = fake.requests
    assert second["time"] - first["time"] >= 1
    assert first["timeout"] == second["timeout"] == SEVEN_SECOND_TIMEOUT


def test_retry_budget_and_malformed_header_backoff(tmp_path, openai_transport):
    fake = openai_transport(
        httpx.Response(503, headers={"Retry-After": "invalid"}),
        httpx.Response(503, headers={"Retry-After": "-9"}),
        httpx.Response(503, headers={"Retry-After": "1.5"}),
        httpx.Response(503),
    )
    waits = []
    role = _configured_role(tmp_path, max_retries=3)
    with (
        OpenAIProvider("summarize", role, transport=fake.transport, sleep=waits.append) as provider,
        pytest.raises(ProviderError, match="summarize chat/completions: HTTP 503") as caught,
    ):
        provider.chat(MESSAGES)
    assert caught.value.status_code == 503
    assert waits == [1, 2, 4]
    assert len(fake.requests) == 4


@pytest.mark.parametrize(("offset", "expected"), [(12, 12), (900, 60), (-3, 0)])
def test_retry_after_http_date(tmp_path, openai_transport, offset, expected):
    now = 1_800_000_000
    fake = openai_transport(
        httpx.Response(429, headers={"Retry-After": formatdate(now + offset, usegmt=True)}),
        _reply(),
    )
    waits = []
    role = _configured_role(tmp_path, max_retries=1)
    with OpenAIProvider(
        "summarize", role, transport=fake.transport, sleep=waits.append, wall_time=lambda: now
    ) as provider:
        assert provider.chat(MESSAGES) == "Done"
    assert waits == [expected]


def test_retry_after_seconds_is_capped(tmp_path, openai_transport):
    fake = openai_transport(httpx.Response(429, headers={"Retry-After": "900"}), _reply())
    waits = []
    with OpenAIProvider(
        "summarize", _configured_role(tmp_path), transport=fake.transport, sleep=waits.append
    ) as provider:
        assert provider.chat(MESSAGES) == "Done"
    assert waits == [60]


def test_read_timeout_is_retried(tmp_path, openai_transport):
    def timeout(request):
        raise httpx.ReadTimeout("synthetic timeout", request=request)

    fake = openai_transport(timeout, _reply())
    waits = []
    role = _configured_role(tmp_path, timeout_s=7, max_retries=1)
    with OpenAIProvider("summarize", role, transport=fake.transport, sleep=waits.append) as provider:
        assert provider.chat(MESSAGES) == "Done"
    assert waits == [1]
    assert len(fake.requests) == 2
    assert all(req["timeout"] == SEVEN_SECOND_TIMEOUT for req in fake.requests)


@pytest.mark.parametrize("failure", ["timeout", "503"])
def test_zero_retries(tmp_path, openai_transport, failure):
    def fail(request):
        if failure == "timeout":
            raise httpx.ReadTimeout("upstream timeout", request=request)
        return httpx.Response(503)

    fake = openai_transport(fail)
    waits = []
    role = _configured_role(tmp_path, max_retries=0)
    with (
        OpenAIProvider("summarize", role, transport=fake.transport, sleep=waits.append) as provider,
        pytest.raises(ProviderError, match="timed out|HTTP 503"),
    ):
        provider.chat(MESSAGES)
    assert len(fake.requests) == 1
    assert waits == []


def test_http_401_removes_upstream_secret_from_diagnostics(
    tmp_path, openai_transport, monkeypatch, capsys, caplog
):
    marker = "synthetic-secret-upstream-echo-95422"
    monkeypatch.setenv("CHAT_KEY", marker)

    def unauthorized(request):
        secret = request.headers["Authorization"].removeprefix("Bearer ")
        return httpx.Response(
            401,
            json={"error": secret},
            headers={"X-Echo": secret},
            extensions={"reason_phrase": secret.encode()},
        )

    fake = openai_transport(unauthorized)
    role = _configured_role(tmp_path, api_key_env="CHAT_KEY")
    caplog.set_level("DEBUG")
    with (
        OpenAIProvider("summarize", role, transport=fake.transport) as provider,
        pytest.raises(ProviderError, match="summarize chat/completions: HTTP 401") as caught,
    ):
        provider.chat(MESSAGES)

    error = caught.value
    out, err = capsys.readouterr()
    artifacts = [path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()]
    for surface in (str(error), repr(error), "".join(traceback.format_exception(error)),
                    out, err, caplog.text, repr(caplog.records), repr(fake.requests)):
        assert marker not in surface
    assert all(marker.encode() not in artifact for artifact in artifacts)
    assert error.__context__ is None
    assert error.__cause__ is None
    assert error.status_code == 401
    assert len(fake.requests) == 1


def test_missing_credential_avoids_http(tmp_path, openai_transport, monkeypatch):
    monkeypatch.delenv("CHAT_KEY", raising=False)
    fake = openai_transport()
    role = _configured_role(tmp_path, api_key_env="CHAT_KEY")
    with (
        OpenAIProvider("summarize", role, transport=fake.transport) as provider,
        pytest.raises(ProviderError, match="summarize chat/completions: .*CHAT_KEY"),
    ):
        provider.chat(MESSAGES)
    assert fake.requests == []


def test_transport_error_drops_unsafe_exception_context(
    tmp_path, openai_transport, monkeypatch, caplog
):
    marker = "synthetic-secret-transport-error-52895"
    monkeypatch.setenv("CHAT_KEY", marker)

    def fail(request):
        secret = request.headers["Authorization"].removeprefix("Bearer ")
        raise httpx.ConnectError(secret, request=request)

    fake = openai_transport(fail)
    role = _configured_role(tmp_path, api_key_env="CHAT_KEY")
    caplog.set_level("DEBUG")
    with (
        OpenAIProvider("summarize", role, transport=fake.transport) as provider,
        pytest.raises(ProviderError, match="request failed") as caught,
    ):
        provider.chat(MESSAGES)
    assert len(fake.requests) == 1
    assert caught.value.__context__ is None
    assert caught.value.__cause__ is None
    assert marker not in "".join(traceback.format_exception(caught.value))
    assert marker not in caplog.text


def test_concurrency_is_shared_across_operations(tmp_path, openai_transport):
    role = _configured_role(tmp_path, max_concurrency=2)
    arrived = 0
    arrived_lock = Lock()
    two_active = Event()
    exceeded = Event()
    release = Event()
    start = Barrier(4)

    def respond(request):
        nonlocal arrived
        with arrived_lock:
            arrived += 1
            if arrived == 2:
                two_active.set()
            elif arrived > 2:
                exceeded.set()
        assert release.wait(5), "concurrency probe did not release requests"
        return _reply() if request.url.path.endswith("/completions") else httpx.Response(200, json={})

    def run(provider, operation):
        start.wait(timeout=5)
        if operation == "chat":
            return provider.chat(MESSAGES)
        return provider.post("embeddings", {"input": ["hello"]})

    fake = openai_transport(respond, respond, respond, respond)
    with (
        OpenAIProvider("summarize", role, transport=fake.transport) as provider,
        ThreadPoolExecutor(max_workers=4) as pool,
    ):
        futures = [pool.submit(run, provider, mode) for mode in ("chat", "embed", "chat", "embed")]
        try:
            assert two_active.wait(5), "configured concurrency was not reached"
            assert not exceeded.wait(0.1), "more than two simultaneous requests reached HTTPX"
        finally:
            release.set()
        assert [future.result() for future in futures] == ["Done", {}, "Done", {}]
    assert fake.peak == 2
    assert len(fake.requests) == 4
