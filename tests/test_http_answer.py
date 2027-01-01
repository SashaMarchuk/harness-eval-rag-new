"""Exercise the answer endpoint using the offline collection fixture."""

import asyncio
import json
import sys
from dataclasses import replace
from threading import Event

import pytest
from fastapi.testclient import TestClient

from mnv import role_contracts
from mnv.catalog import open_catalog
from mnv.catalog_keys import create_key, revoke_key
from mnv.cli import main
from mnv.config import RoleConfig, load_config
from mnv.http_server import create_app
from mnv.providers import ProviderError
from mnv.read_budget import current_budget
from mnv.role_chat import chat_role_json


@pytest.fixture
def answer_service(access_collections, monkeypatch):
    config = load_config()
    with open_catalog(config.data_dir) as db:
        db.execute("INSERT INTO users(name, is_admin) VALUES ('alex', 1), ('bea', 0)")
        admin, _ = create_key(db, "alex", None)
        reader, _ = create_key(db, "bea", None)
    calls = []

    def replay(config, role, messages, schema, **kwargs):
        assert role == "answer"
        calls.append(messages[0]["content"])
        return {"claims": [{"text": "Travel costs rose.", "citations": [
            "2026-01-07-budget-review#w0001"
        ]}]}

    monkeypatch.setattr(role_contracts, "chat_role_json", replay)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        admin_headers = {"Authorization": f"Bearer {admin}"}
        reader_headers = {"Authorization": f"Bearer {reader}"}
        yield client, admin_headers, reader_headers, calls


@pytest.mark.parametrize("grants", ["single", "multiple"])
def test_ask_mode_mismatch_before_answer(access_collections, monkeypatch, grants):
    config = load_config()
    if grants == "single":
        config = replace(config, collections={"finance": config.collections["finance"]})
    config = replace(config, language_mode="english", mode_explicit=True)
    with open_catalog(config.data_dir) as db:
        db.execute("INSERT INTO users(name, is_admin) VALUES ('alex', 1)")
        admin, _ = create_key(db, "alex", None)

    def unexpected_call(*args, **kwargs):
        pytest.fail("The answer provider received a question for a mismatched store")

    monkeypatch.setattr(role_contracts, "chat_role_json", unexpected_call)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        response = client.post(
            "/api/ask", headers={"Authorization": f"Bearer {admin}"},
            json={"question": "budget", "collections": ["finance"]},
        )
    assert response.status_code == 503
    assert len(response.text.splitlines()) == 1
    assert "multilingual" in response.text and "english" in response.text
    assert "mnv rebuild --collection finance" in response.text


def test_access_applies(answer_service):
    client, _, reader, calls = answer_service
    body = {"question": "How much did we spend?", "collections": ["finance"]}
    response = client.post("/api/ask", headers=reader, json=body)
    assert response.status_code == 200
    assert response.json()["abstained"]
    assert response.json()["closest_hits"] == response.json()["claims"] == []
    assert not calls
    assert response.json() == client.post(
        "/api/ask", headers=reader, json={**body, "collections": ["missing"]}
    ).json()


def test_answer_matches_cli(answer_service, capsys):
    client, admin, _, calls = answer_service
    question = "What happened to travel costs?"
    response = client.post("/api/ask", headers=admin, json={"question": question})
    assert response.status_code == 200
    assert not response.json()["abstained"]
    capsys.readouterr()
    assert main(["ask", question, "--json"]) == 0
    assert response.json() == json.loads(capsys.readouterr().out)
    assert len(calls) == 2 and calls[0] == calls[1]
    assert "Travel costs went up" in calls[0]


def test_ask_credentials(answer_service, monkeypatch):
    client, admin, _, calls = answer_service
    with open_catalog(load_config().data_dir) as db:
        expired, _ = create_key(db, "alex", "2000-01-01")
        revoked, key_id = create_key(db, "alex", None)
        revoke_key(db, key_id)
    opened = []
    monkeypatch.setattr("mnv.find.open_find_store", lambda ref: opened.append(ref))
    for key in (None, "mnv_unknown", expired, revoked):
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        response = client.post("/api/ask", headers=headers, json={"question": "budget"})
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
    response = client.post("/api/ask", headers=admin, params={"key": "mnv_unknown"})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert not opened and not calls


def test_ask_malformed_bodies(answer_service):
    client, admin, _, calls = answer_service
    for body in (
        b"{", b"[]", b"{}", b'{"question":null}', b'{"question":" "}',
        b'{"question":42}', b'{"question":"q","collections":null}',
        b'{"question":"q","collections":"finance"}', b'{"question":"q","collections":[1]}',
        b'{"question":"q","private":"Confidential"}', rb'{"question":"\ud800"}',
    ):
        response = client.post("/api/ask", headers=admin, content=body)
        assert response.status_code == 400
        assert "Confidential" not in response.text
    assert not calls


def _stream_ask(client, admin, framing, chunks, delay=0):
    scope = {
        "type": "http", "method": "POST", "path": "/api/ask", "query_string": b"",
        "headers": [(b"host", b"localhost:8765"), (b"authorization", admin["Authorization"].encode())]
        + framing,
    }
    messages = []
    reads = []

    async def receive():
        index = len(reads)
        reads.append(index)
        await asyncio.sleep(delay)
        return {"type": "http.request", "body": chunks[index], "more_body": index + 1 < len(chunks)}

    async def send(message):
        messages.append(message)

    client.portal.call(client.app, scope, receive, send)
    return messages, reads


@pytest.mark.parametrize("framing", [
    [], [(b"content-length", b"12")], [(b"transfer-encoding", b"chunked")],
])
def test_ask_stream_limit(answer_service, monkeypatch, framing):
    client, admin, _, calls = answer_service
    monkeypatch.setattr("mnv.http_server.build_answer", pytest.fail)
    data = b'{"question":"budget"}'.ljust(65536)
    messages, reads = _stream_ask(client, admin, framing, [data, b"secret", b"unread"])
    assert reads == [0, 1]
    assert messages[0]["status"] == 413
    assert not any(message.get("body") for message in messages)
    assert not calls


def test_ask_field_limits(answer_service, monkeypatch):
    client, admin, _, calls = answer_service
    monkeypatch.setattr("mnv.http_server.build_answer", pytest.fail)
    for body in (
        {"question": "secret".ljust(4001, "é")},
        {"question": "budget", "collections": ["secret"] * 51},
    ):
        response = client.post("/api/ask", headers=admin, json=body)
        assert response.status_code == 400
        assert not response.content
    assert not calls


def test_ask_exact_limits(answer_service):
    client, admin, _, calls = answer_service
    body = {"question": "budget".ljust(4000, "é"), "collections": ["finance"] * 50}
    data = json.dumps(body, ensure_ascii=False).encode().ljust(65536)
    messages, reads = _stream_ask(client, admin, [], [data[:100], data[100:]])
    assert reads == [0, 1]
    assert messages[0]["status"] == 200
    assert len(calls) == 1


def test_ask_upload_timeout(answer_service, monkeypatch):
    _, admin, _, calls = answer_service
    config = load_config()
    config = replace(config, limits=replace(config.limits, timeout_s=0.5))
    monkeypatch.setattr("mnv.http_server.build_answer", pytest.fail)
    with TestClient(create_app(config)) as client:
        messages, reads = _stream_ask(client, admin, [], [b'{"question":"secret', b'"}'], delay=0.3)
    assert reads == [0, 1]
    assert messages[0]["status"] == 504
    assert not any(message.get("body") for message in messages)
    assert not calls


def test_ask_upload_uses_provider_budget(answer_service, monkeypatch):
    client, admin, _, calls = answer_service
    remaining = []
    replay = role_contracts.chat_role_json

    def provider(*args, **kwargs):
        remaining.append(current_budget.get().remaining())
        return replay(*args, **kwargs)

    monkeypatch.setattr(role_contracts, "chat_role_json", provider)
    messages, _ = _stream_ask(client, admin, [], [b'{"question":"budget"}'], delay=0.1)
    assert messages[0]["status"] == 200
    assert len(calls) == 1
    assert 0 < remaining[0] <= load_config().limits.timeout_s - 0.1


def test_ask_provider_error(answer_service, monkeypatch, caplog):
    client, admin, _, _ = answer_service

    def fail(*args, **kwargs):
        raise ProviderError("Private provider detail")

    monkeypatch.setattr(role_contracts, "chat_role_json", fail)
    response = client.post("/api/ask", headers=admin, json={"question": "budget"})
    assert response.status_code == 503
    assert "Private provider detail" not in response.text + caplog.text


def test_ask_command_deadline(answer_service, monkeypatch, tmp_path, offline_network):
    _, admin, _, _ = answer_service
    started = tmp_path / "started"
    config = load_config()
    config = replace(config, limits=replace(config.limits, timeout_s=1))
    config.models["answer"] = RoleConfig("command", {
        "argv": [sys.executable, "-c", "import sys,time; open(sys.argv[1],'w').close(); time.sleep(5)",
                 str(started)],
        "timeout_s": 6,
    })
    finished = Event()

    def run_command(*args, **kwargs):
        try:
            return chat_role_json(*args, **kwargs)
        finally:
            finished.set()

    monkeypatch.setattr(role_contracts, "chat_role_json", run_command)
    with TestClient(create_app(config, allow_isolated_commands=True), base_url="http://localhost:8765") as client:
        response = client.post("/api/ask", headers=admin, json={"question": "What happened to travel costs?"})
        assert response.status_code == 504
        assert started.exists()
        assert finished.wait(2)


def test_ask_rate_limit(answer_service):
    _, admin, _, calls = answer_service
    config = load_config()
    config = replace(config, limits=replace(config.limits, requests_per_minute=1))
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        for expected in (200, 429):
            response = client.post("/api/ask", headers=admin, json={"question": "budget"})
            assert response.status_code == expected
    assert len(calls) == 1


@pytest.mark.parametrize("role, settings", [
    ("answer", {}),
    ("classify", {"rerank": "classify"}),
    ("classify", {"support_check": True}),
])
def test_ask_blocks_commands_before_dispatch(answer_service, monkeypatch, role, settings):
    _, admin, _, calls = answer_service
    config = load_config()
    config = replace(config, answer=replace(config.answer, **settings))
    config.models[role] = RoleConfig("command", {"argv": [sys.executable, "-c", "raise SystemExit"]})
    monkeypatch.setattr("mnv.http_server.build_answer", pytest.fail)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        response = client.post("/api/ask", headers=admin, json={"question": "budget"})
        assert response.status_code == 503
        assert not response.content
    assert not calls


def test_ask_ignores_unused_commands(answer_service):
    _, admin, _, calls = answer_service
    config = load_config()
    for role in ("classify", "summarize", "judge"):
        config.models[role] = RoleConfig("command", {"argv": [sys.executable, "-c", "raise SystemExit"]})
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        response = client.post("/api/ask", headers=admin, json={"question": "budget"})
        assert response.status_code == 200
    assert len(calls) == 1


def test_ask_checks_request_before_command_policy(answer_service):
    _, admin, _, calls = answer_service
    config = load_config()
    config = replace(config, limits=replace(config.limits, requests_per_minute=3))
    config.models["answer"] = RoleConfig("command", {"argv": [sys.executable, "-c", "raise SystemExit"]})
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        assert client.post("/api/ask", json={}).status_code == 401
        assert client.post("/api/ask", headers=admin, json={}).status_code == 400
        assert client.post("/api/ask", headers=admin, content=b" " * 65537).status_code == 413
        for expected in (503, 429):
            response = client.post("/api/ask", headers=admin, json={"question": "budget"})
            assert response.status_code == expected
    assert not calls
