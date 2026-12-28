"""Exercise the answer surfaces with synthetic evidence and recorded replies."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv import local_translation, role_chat, role_contracts, translation
from mnv.catalog import open_catalog
from mnv.catalog_keys import create_key
from mnv.cli import main
from mnv.config import RoleConfig, load_config
from mnv.embeddings import HashEmbedder
from mnv.http_server import create_app
from mnv.providers import ProviderError
from mnv.read_budget import current_budget

ORIGINAL = "La reunión será el lunes por la mañana"
ENGLISH = "The meeting is on Monday morning"
QUESTION = "Коли відбудеться зустріч?"
TRANSLATED = "When is the meeting?"


@pytest.fixture
def bilingual_store(tmp_path, monkeypatch, capsys, offline_network):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "language: {mode: english}\nmodels: {embed: {type: hash}}\n"
        "sources: {team: {type: folder, path: meetings}}\n"
        "collections: {team: {}}\nrouting: {rules: [{folder: team/, collection: team}]}\n"
    )
    folder = Path("meetings/team")
    folder.mkdir(parents=True)
    (folder / "plan.srt").write_text(f"1\n00:00:04,000 --> 00:00:06,000\nAda: {ORIGINAL}")
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: {ORIGINAL: ENGLISH}[text])
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    capsys.readouterr()
    inputs = []
    embed = HashEmbedder.embed_query

    def spy(self, text):
        inputs.append(text)
        return embed(self, text)

    monkeypatch.setattr(HashEmbedder, "embed_query", spy)
    return inputs


@pytest.fixture
def service(bilingual_store, monkeypatch):
    config = load_config()
    with open_catalog(config.data_dir) as db:
        db.execute("INSERT INTO users(name, is_admin) VALUES ('alex', 1)")
        key, _ = create_key(db, "alex", None)
    calls = []

    def translate(config, text, language):
        calls.append((text, language))
        return TRANSLATED

    def reply(config, role, messages, schema, **kwargs):
        prompt = messages[0]["content"]
        assert role == "answer"
        assert QUESTION in prompt and "question's language (uk)" in prompt
        assert ENGLISH in prompt
        window = next(line[4:] for line in prompt.splitlines() if line.startswith("ID: "))
        return {"claims": [{"text": "У понеділок", "citations": [window]}]}

    monkeypatch.setattr(translation, "translate", translate)
    monkeypatch.setattr(role_contracts, "chat_role_json", reply)
    return config, {"Authorization": f"Bearer {key}"}, calls, bilingual_store


def check_result(result):
    assert result["question_original"] == QUESTION
    assert result["question"] == TRANSLATED
    assert result["question_language"] == "uk"
    assert result["translation_status"] == "translated"
    claim, = result["claims"]
    assert claim["text"] == "У понеділок"
    citation, = claim["citations"]
    assert citation["speakers"] == ["Ada"] and citation["time"] == "00:00:04"
    assert citation["collection"] == "team" and citation["language"] == "es"
    assert ORIGINAL in citation["text_original"] and ENGLISH in citation["text"]


def test_cli_answer(service, capsys):
    _, _, calls, inputs = service
    assert main(["ask", QUESTION, "--json"]) == 0
    check_result(json.loads(capsys.readouterr().out))
    assert main(["ask", QUESTION]) == 0
    output = capsys.readouterr().out
    for value in (QUESTION, TRANSLATED, "У понеділок", "Ada", "00:00:04", "team"):
        assert value in output
    assert output.index(ORIGINAL) < output.index(ENGLISH)
    assert calls == [(QUESTION, "uk")] * 2 and inputs == [TRANSLATED] * 2


@pytest.mark.parametrize("mode", ["english", "multilingual"])
def test_answer_eval_provider_parity(bilingual_store, capsys, monkeypatch, mode):
    question = "¿Cuándo se celebrará la reunión?"
    config = Path("mnv.yaml")
    config.write_text(
        f"language: {{mode: {mode}}}\n"
        "models: {embed: {type: hash}, translate: {type: command, argv: [fake]}}\n"
    )
    store = str(load_config().index_dir / "team")
    if mode == "multilingual":
        store = "other"
        assert main(["ingest", "meetings/team/plan.srt", "--store", store]) == 0
        capsys.readouterr()
    row = {
        "qid": "one", "query": question, "reference_answer": "El lunes",
        "relevant": [{"meeting_id": "plan", "first": 1, "last": 1}],
    }
    Path("gold.jsonl").write_text(json.dumps(row) + "\n")
    calls = []

    def provider(config, role, messages, schema):
        assert config.models[role].provider == "command"
        calls.append(messages)
        return TRANSLATED

    def reply(config, role, messages, schema, **kwargs):
        if role == "judge":
            return {"verdict": 1, "reason": "Correct"}
        assert role == "answer"
        prompt = messages[0]["content"]
        assert question in prompt
        assert (ENGLISH if mode == "english" else ORIGINAL) in prompt
        window = next(line[4:] for line in prompt.splitlines() if line.startswith("ID: "))
        return {"claims": [{"text": "El lunes", "citations": [window]}]}

    monkeypatch.setattr(local_translation, "load_model", lambda: pytest.fail("unexpected local model"))
    monkeypatch.setattr(role_chat, "chat_role_json", provider)
    monkeypatch.setattr(role_contracts, "chat_role_json", reply)
    options = ["--store", store, "--json"]
    assert main(["find", question, *options]) == 0
    capsys.readouterr()
    for stage in ("retrieval", "answer"):
        assert main(["eval", stage, "--gold", "gold.jsonl", *options]) == 0
        report = json.loads(capsys.readouterr().out)
        assert report["translate_provider"] == "command"
    assert report["metrics"]["faithfulness"] == report["metrics"]["correctness"] == 1
    assert bilingual_store == [TRANSLATED if mode == "english" else question] * 3
    assert calls == ([translation.messages(question, "es")] * 3 if mode == "english" else [])


@pytest.mark.parametrize("stage", ["retrieval", "answer"])
@pytest.mark.parametrize("provider", ["openai", "command"])
def test_eval_translation_replay(bilingual_store, capsys, monkeypatch, stage, provider):
    query = "¿Cuándo se celebrará la reunión?"
    settings = (
        "type: openai, model: fake, base_url: http://localhost"
        if provider == "openai" else "type: command, argv: [fake]"
    )
    Path("mnv.yaml").write_text(
        "models:\n  embed: {type: hash}\n  answer: {type: command, argv: [answer]}\n"
        f"  translate: {{{settings}}}\n"
    )
    row = {
        "qid": "one", "query": query,
        "relevant": [{"meeting_id": "plan", "first": 1, "last": 1}],
    }
    Path("gold.jsonl").write_text(json.dumps(row) + "\n")
    store = str(load_config().index_dir / "team")
    args = ["eval", stage, "--gold", "gold.jsonl", "--store", store, "--json"]
    replay = [*args, "--replay", "cache"]
    prompt = translation.messages(query, "es")
    model = "fake" if provider == "openai" else ["fake"]
    key = role_chat.replay_key("translate", model, prompt)
    calls = []

    def chat(self, messages):
        calls.append(self.role)
        assert messages == prompt
        return TRANSLATED

    def command(self, messages, schema):
        calls.append(self.role)
        if self.role == "answer":
            return b'{"claims":[]}'
        assert messages == prompt and schema == {"type": "string"}
        return json.dumps(TRANSLATED).encode()

    monkeypatch.setattr(translation.OpenAIProvider, "chat", chat)
    monkeypatch.setattr(role_chat.CommandProvider, "request", command)
    assert main(replay) == 1
    assert f"translate replay miss: {key}" in capsys.readouterr().err
    assert not calls and not bilingual_store

    assert main([*replay, "--record"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["translate_provider"] == provider
    assert calls == (["translate", "answer"] if stage == "answer" else ["translate"])
    path = Path("cache/replies.jsonl")
    lines = path.read_text().splitlines()
    assert len(lines) == len(calls)
    entry = json.loads(lines[0])
    assert entry["key"] == key
    if provider == "openai":
        assert entry["reply"] == TRANSLATED

    calls.clear()
    assert main(replay) == 0
    assert json.loads(capsys.readouterr().out) == report
    assert not calls and bilingual_store == [TRANSLATED, TRANSLATED]
    assert path.read_text().splitlines() == lines

    def fail(*args):
        raise ProviderError("offline failure")

    monkeypatch.setattr(translation.OpenAIProvider, "chat", fail)
    monkeypatch.setattr(role_chat.CommandProvider, "request", fail)
    assert main(["eval", "retrieval", *args[2:]]) == 0
    assert bilingual_store[-1] == query


@pytest.mark.parametrize("unset", [False, True])
def test_http_unset_mode(service, monkeypatch, unset):
    config, headers, calls, inputs = service
    if unset:
        from dataclasses import replace

        config = replace(config, mode_explicit=False)
    translate = translation.translate

    def timed(*args):
        assert 0 < current_budget.get().remaining() <= config.limits.timeout_s
        return translate(*args)

    monkeypatch.setattr(translation, "translate", timed)
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        body = {"question": QUESTION}
        assert client.post("/api/ask", json=body).status_code == 401
        assert client.post("/api/ask", headers=headers, json={**body, "collections": []}).json()["abstained"]
        assert not calls and not inputs
        response = client.post("/api/ask", headers=headers, json=body)
        assert response.status_code == 200
        check_result(response.json())
    assert calls == [(QUESTION, "uk")] and inputs == [TRANSLATED]


def test_command_gate(service):
    config, headers, calls, inputs = service
    config.models["translate"] = RoleConfig("command", {"argv": ["unused"]})
    for allowed, expected in ((False, 503), (True, 200)):
        app = create_app(config, allow_isolated_commands=allowed)
        with TestClient(app, base_url="http://localhost:8765") as client:
            response = client.post("/api/ask", headers=headers, json={"question": QUESTION})
            assert response.status_code == expected
            if allowed:
                check_result(response.json())
            else:
                assert not calls and not inputs and not response.content


def test_command_not_needed_for_english(service, monkeypatch):
    config, headers, calls, inputs = service
    config.models["translate"] = RoleConfig("command", {"argv": ["unused"]})
    monkeypatch.setattr(role_contracts, "chat_role_json", lambda *a, **kw: {"claims": []})
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        response = client.post("/api/ask", headers=headers, json={"question": TRANSLATED})
        assert response.status_code == 200
        assert response.json()["translation_status"] == "english"
    assert not calls and inputs == [TRANSLATED]


def test_cli_redacts_question_and_claim(service, monkeypatch, capsys):
    secret = "synthetic-credential-value"
    monkeypatch.setenv("TEST_KEY", secret)
    path = Path("mnv.yaml")
    path.write_text(path.read_text().replace(
        "embed: {type: hash}",
        "embed: {type: hash}, answer: {type: openai, base_url: local, model: fake, api_key_env: TEST_KEY}",
    ))
    monkeypatch.setattr(role_contracts, "chat_role_json", lambda *a, **kw: {
        "claims": [{"text": secret, "citations": []}],
    })
    assert main(["ask", f"{QUESTION} {secret}"]) == 0
    output = capsys.readouterr().out
    assert secret not in output and "<redacted>" in output


@pytest.mark.parametrize("failure", ["failed", "unavailable"])
def test_answer_fallback(service, monkeypatch, capsys, failure):
    config, headers, _, inputs = service

    def fail(*args):
        if failure == "unavailable":
            raise ImportError("private detail")
        raise ProviderError("private detail")

    monkeypatch.setattr(translation, "translate", fail)
    monkeypatch.setattr(role_contracts, "chat_role_json", lambda *a, **kw: {"claims": []})
    with TestClient(create_app(config), base_url="http://localhost:8765") as client:
        response = client.post("/api/ask", headers=headers, json={"question": QUESTION})
        assert response.status_code == 200
        assert "private detail" not in response.text
        result = response.json()
        assert result["abstained"] and result["translation_status"] == "not translated"
        assert result["question"] == result["question_original"] == QUESTION
        hit, = result["closest_hits"]
        assert ORIGINAL in hit["text_original"] and ENGLISH in hit["text"] and hit["language"] == "es"
    assert main(["ask", QUESTION]) == 0
    output = capsys.readouterr().out
    assert "not translated" in output.lower() and "private detail" not in output
    assert inputs == [QUESTION, QUESTION]
