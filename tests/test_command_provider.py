import json
import sys
from decimal import Decimal

import httpx
import pytest
import yaml

from mnv.config import RoleConfig, load_config
from mnv.providers import ProviderError
from mnv.role_chat import chat_role_json

MESSAGES = [
    {"role": "system", "content": "Summarize the discussion."},
    {"role": "user", "content": "Рішення про реліз."},
]
SCHEMA = {
    "type": "object",
    "required": ["summary"],
    "properties": {"summary": {"type": "string"}},
}
PROBABILITY = {
    "type": "object",
    "required": ["p_yes"],
    "properties": {"p_yes": {"type": "number", "minimum": 0, "maximum": 1}},
}


def _load_models(tmp_path, **models):
    path = tmp_path / "models.yaml"
    path.write_text(yaml.safe_dump({"models": models}), encoding="utf-8")
    return load_config(path, environ={})


def test_configured_summarize_writes_prompt_and_reads_output_file(tmp_path, offline_network):
    script = tmp_path / "summarize.py"
    capture = tmp_path / "request.txt"
    script.write_text(
        """
import json
import sys
from pathlib import Path

capture, schema, output = map(Path, sys.argv[1:])
capture.write_bytes(sys.stdin.buffer.read())
assert json.loads(schema.read_text(encoding='utf-8'))['required'] == ['summary']
output.write_text(json.dumps({'summary': 'Release approved.'}), encoding='utf-8')
print('unrelated output')
""",
        encoding="utf-8",
    )
    config = _load_models(tmp_path, summarize={
        "type": "command",
        "argv": [sys.executable, str(script), str(capture), "{schema_file}", "{out_file}"],
    })

    assert chat_role_json(config, "summarize", MESSAGES, SCHEMA) == {"summary": "Release approved."}
    prompt = capture.read_text(encoding="utf-8")
    assert 0 <= prompt.find(MESSAGES[0]["content"]) < prompt.find(MESSAGES[1]["content"])
    assert json.dumps(SCHEMA) not in prompt


@pytest.fixture
def recording_command(tmp_path, offline_network):
    log = tmp_path / "requests.jsonl"
    responses = tmp_path / "responses.json"
    script = tmp_path / "record.py"
    script.write_text(
        """
import json
import sys
from pathlib import Path

records, responses = map(Path, sys.argv[1:3])
argv = sys.argv[3:]
schema = Path(argv[0].removeprefix('schema=')) if argv else None
output = Path(argv[2].removeprefix('output=')) if argv else None
record = {'prompt': sys.stdin.buffer.read().decode('utf-8'), 'argv': argv}
if schema:
    record['schema'] = schema.read_text(encoding='utf-8')
previous = records.read_text(encoding='utf-8').splitlines() if records.exists() else []
with records.open('a', encoding='utf-8') as stream:
    print(json.dumps(record), file=stream)
reply = json.loads(responses.read_text(encoding='utf-8'))[len(previous)]
if output:
    output.write_text(reply, encoding='utf-8')
    print('unrelated output')
else:
    print(reply)
""",
        encoding="utf-8",
    )

    def configure(role, replies, *, argv=(), **options):
        responses.write_text(json.dumps(replies), encoding="utf-8")
        return _load_models(tmp_path, **{role: {
            "type": "command",
            "argv": [sys.executable, str(script), str(log), str(responses), *argv],
            **options,
        }})

    def records():
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

    return configure, records


def test_wrapped_reply_preserves_exact_numbers(recording_command):
    configure, records = recording_command
    config = configure(
        "classify", ['{"result": {"structured": {"p_yes": 0.4}}}'] * 2,
        output_field="result.structured",
    )
    try:
        result = chat_role_json(config, "classify", MESSAGES, PROBABILITY)
    except ProviderError as error:
        result = str(error)
    assert result == {"p_yes": Decimal("0.4")}
    assert len(records()) == 1


def _http_reply(content):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def _http_config(tmp_path, role, **options):
    return _load_models(tmp_path, **{role: {
        "type": "openai", "base_url": "http://model.example.test/v1", "model": "chat-model",
        **options,
    }})


@pytest.mark.parametrize("role", ["summarize", "answer", "classify", "judge"])
def test_each_chat_role_dispatches_to_both_adapters(
    role, tmp_path, recording_command, openai_transport,
):
    reply = '{"summary": "Ready"}'
    configure, records = recording_command
    config = configure(role, [reply])
    assert chat_role_json(config, role, MESSAGES, SCHEMA) == {"summary": "Ready"}
    record, = records()
    assert f"Reply with JSON matching this schema:\n{json.dumps(SCHEMA)}" in record["prompt"]

    fake = openai_transport(_http_reply(reply))
    http_config = _http_config(tmp_path, role)
    assert chat_role_json(http_config, role, MESSAGES, SCHEMA, transport=fake.transport) == {
        "summary": "Ready",
    }
    request, = fake.requests
    assert request["path"] == "/v1/chat/completions"
    assert request["body"]["messages"] == MESSAGES


def test_literal_tokens_and_fresh_files_during_correction(recording_command):
    configure, records = recording_command
    schema = {**SCHEMA, "description": "Реліз {out_file} {schema_file} {schema}"}
    config = configure(
        "answer", ["{}", '{"summary": "Ready"}'],
        argv=("schema={schema_file}", "prefix:{schema}", "output={out_file}", "", "{other}"),
    )

    assert chat_role_json(config, "answer", MESSAGES, schema) == {"summary": "Ready"}
    first, second = records()
    assert first["argv"][0] != second["argv"][0]
    assert first["argv"][2] != second["argv"][2]
    for record in (first, second):
        assert json.loads(record["schema"]) == schema
        assert record["argv"][1] == f"prefix:{record['schema']}"
        assert record["argv"][3:] == ["", "{other}"]
        assert "Reply with JSON matching this schema" not in record["prompt"]
    assert "constraint (required) failed" in second["prompt"]


@pytest.mark.parametrize("adapter", ["command", "openai"])
@pytest.mark.parametrize(("bad_reply", "detail"), [
    ("{bad", "invalid JSON"),
    ('{"p_yes": 1.0000000000000000000000001}', "constraint (maximum) failed"),
    ('{"p_yes": 0.1}', "role check failed"),
    ('{"p_yes": NaN}', "invalid JSON"),
])
def test_bounded_correction_and_next_item(
    adapter, bad_reply, detail, tmp_path, recording_command, openai_transport,
):
    configure, records = recording_command
    good = '{"p_yes": 0.4}'
    replies = [bad_reply, good, bad_reply, bad_reply, good]
    if adapter == "command":
        replies = [
            '{"nested": {"value": ' + reply + '}}' if reply not in ("{bad", '{"p_yes": NaN}')
            else reply
            for reply in replies
        ]
        config = configure("classify", replies, output_field="nested.value")
        transport = None
    else:
        config = _http_config(tmp_path, "classify", json_mode="prompt")
        fake = openai_transport(*map(_http_reply, replies))
        transport = fake.transport

    def call():
        return chat_role_json(
            config, "classify", MESSAGES, PROBABILITY,
            check=lambda result: result["p_yes"] >= Decimal("0.2"), transport=transport,
        )

    assert call() == {"p_yes": Decimal("0.4")}
    with pytest.raises(ProviderError, match="after one correction") as failure:
        call()
    assert detail in str(failure.value)
    assert call() == {"p_yes": Decimal("0.4")}

    if adapter == "command":
        prompts = [record["prompt"] for record in records()]
    else:
        prompts = [request["body"]["messages"][-1]["content"] for request in fake.requests]
    assert len(prompts) == 5
    assert prompts[0] == prompts[2] == prompts[4]
    assert prompts[1] == prompts[3]
    assert f"Correct the previous JSON reply ({detail})." in prompts[1]


@pytest.mark.parametrize("wrong_wrapper", ['{}', '{"nested": []}', '{"nested": {}}'])
def test_invalid_wrapper_gets_safe_correction(recording_command, wrong_wrapper):
    configure, records = recording_command
    config = configure(
        "classify", [wrong_wrapper, '{"nested": {"secret-field": {"p_yes": 0.4}}}'],
        output_field="nested.secret-field",
    )

    assert chat_role_json(config, "classify", MESSAGES, PROBABILITY) == {"p_yes": Decimal("0.4")}
    first, second = records()
    assert "Correct the previous JSON reply (missing or invalid output field)." in second["prompt"]
    assert "secret-field" not in first["prompt"] and "secret-field" not in second["prompt"]


@pytest.mark.parametrize("role", ["summarize", "answer", "classify", "judge", "embed"])
def test_unavailable_roles_do_not_open_providers(role, tmp_path, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("opened a provider for an unavailable chat role")

    monkeypatch.setattr("mnv.role_chat.CommandProvider", unexpected)
    monkeypatch.setattr("mnv.role_chat.OpenAIProvider", unexpected)
    config = _load_models(tmp_path)
    if role == "embed":
        config.models[role] = RoleConfig("command", {"argv": ["unused"]})
        with pytest.raises(ProviderError, match="embed.*cannot be used for chat"):
            chat_role_json(config, role, MESSAGES, SCHEMA)
    else:
        with pytest.raises(ProviderError, match=f"{role}.*off"):
            chat_role_json(config, role, MESSAGES, SCHEMA)
        del config.models[role]
        with pytest.raises(ProviderError, match=f"{role}.*off"):
            chat_role_json(config, role, MESSAGES, SCHEMA)


def test_command_launch_failure_bypasses_correction(tmp_path, monkeypatch):
    calls = []

    def fail(argv, **_kwargs):
        calls.append(argv)
        raise FileNotFoundError("private executable name")

    monkeypatch.setattr("mnv.command_provider.subprocess.run", fail)
    config = _load_models(tmp_path, answer={"type": "command", "argv": ["private executable name"]})
    with pytest.raises(ProviderError, match="answer command:") as failure:
        chat_role_json(config, "answer", MESSAGES, SCHEMA)
    assert "private executable name" not in str(failure.value)
    assert len(calls) == 1


def test_http_transport_failure_bypasses_correction(tmp_path, openai_transport):
    fake = openai_transport(httpx.Response(401))
    config = _http_config(tmp_path, "answer")
    with pytest.raises(ProviderError, match="answer.*HTTP 401"):
        chat_role_json(config, "answer", MESSAGES, SCHEMA, transport=fake.transport)
    assert len(fake.requests) == 1
