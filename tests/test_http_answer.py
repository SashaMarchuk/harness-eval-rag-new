"""Exercise the answer endpoint using the offline collection fixture."""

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
from mnv.role_chat import chat_role_json


@pytest.fixture
def answer_service(two_collections, monkeypatch):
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
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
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
