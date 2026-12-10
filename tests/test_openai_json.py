import json
import sys
from copy import deepcopy
from decimal import Decimal

import httpx
import pytest

from mnv import providers
from mnv.config import RoleConfig
from mnv.provider_json import chat_json

MESSAGES = [{"role": "user", "content": "Summarize this discussion."}]
SCHEMA = {
    "type": "object",
    "required": ["summary"],
    "properties": {"summary": {"type": "string"}},
}
RESULT = {"summary": "Done"}


def _reply(content=None):
    if content is None:
        content = json.dumps(RESULT)
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def _client(fake, *, role="summarize", base_url="http://127.0.0.1:11434/v1",
            model="test-model", **options):
    config = RoleConfig("openai", {"base_url": base_url, "model": model, **options})
    return providers.OpenAIProvider(role, config, transport=fake.transport)


def _call(client, messages=MESSAGES, schema=SCHEMA, **kwargs):
    return chat_json(client, messages, schema, **kwargs)


def _formats(fake):
    return [
        request["body"].get("response_format", {}).get("type")
        for request in fake.requests
    ]


def test_hosted_schema_format(openai_transport, monkeypatch):
    monkeypatch.setenv("MNV_FAKE_JSON_KEY", "fake-json-token")
    fake = openai_transport(_reply())
    with _client(
        fake, base_url="https://model.example.test/api/v1", model="hosted-schema",
        api_key_env="MNV_FAKE_JSON_KEY",
    ) as client:
        result = _call(client)

    request, = fake.requests
    assert request["path"] == "/api/v1/chat/completions"
    assert request["authorized"]
    assert request["body"]["model"] == "hosted-schema"
    assert _formats(fake) == ["json_schema"]
    assert request["body"]["response_format"]["json_schema"]["schema"] == SCHEMA
    assert request["body"]["messages"] == MESSAGES
    assert result == RESULT


def test_object_format_is_reused_across_clients(openai_transport):
    fake = openai_transport(httpx.Response(400), _reply(), _reply())
    with _client(fake, model="object-format") as client:
        assert _call(client) == RESULT
    with _client(fake, model="object-format", base_url="http://127.0.0.1:11434/v1/") as client:
        assert _call(client) == RESULT

    assert _formats(fake) == ["json_schema", "json_object", "json_object"]
    assert all(not request["authorized"] for request in fake.requests)
    for entry in fake.requests[1:]:
        instruction = entry["body"]["messages"][-1]["content"]
        assert "JSON" in instruction and json.dumps(SCHEMA) in instruction


def test_prompt_format_reuses_schema_in_fresh_messages(openai_transport):
    fake = openai_transport(httpx.Response(400), httpx.Response(400), _reply(), _reply())
    messages = deepcopy(MESSAGES)
    schema = deepcopy(SCHEMA)
    with _client(fake, model="prompt-fallback") as client:
        assert _call(client, messages, schema) == RESULT
        assert _call(client, messages, schema) == RESULT

    assert _formats(fake) == ["json_schema", "json_object", None, None]
    first, second = [request["body"]["messages"] for request in fake.requests[-2:]]
    assert first == second
    assert any(json.dumps(SCHEMA) in message["content"] for message in first)
    assert messages == MESSAGES
    assert schema == SCHEMA


@pytest.mark.parametrize("change", ["base_url", "model", "role"])
def test_format_cache_is_scoped_to_endpoint_model_and_role(openai_transport, change):
    options = {"role": "summarize", "model": f"isolated-{change}"}
    fake = openai_transport(httpx.Response(400), _reply(), _reply())
    with _client(fake, **options) as client:
        assert _call(client) == RESULT
    options[change] = {
        "base_url": "http://127.0.0.1:11434/alternate/v1",
        "model": "different-model",
        "role": "answer",
    }[change]
    with _client(fake, **options) as client:
        assert _call(client) == RESULT

    assert _formats(fake) == ["json_schema", "json_object", "json_schema"]


def test_forced_prompt_format_does_not_set_auto_cache(openai_transport):
    fake = openai_transport(_reply(), _reply())
    with _client(fake, model="forced-prompt", json_mode="prompt") as client:
        assert _call(client) == RESULT
    with _client(fake, model="forced-prompt") as client:
        assert _call(client) == RESULT

    assert _formats(fake) == [None, "json_schema"]
    messages = fake.requests[0]["body"]["messages"]
    assert any(json.dumps(SCHEMA) in message["content"] for message in messages)


@pytest.mark.parametrize("status", [401, 403, 404, 422, 429, 500])
def test_format_fallback_is_limited_to_http_400(openai_transport, status):
    fake = openai_transport(httpx.Response(status))
    with (
        _client(fake, model=f"format-http-{status}", max_retries=0) as client,
        pytest.raises(providers.ProviderError) as error,
    ):
        _call(client)

    assert error.value.status_code == status
    assert _formats(fake) == ["json_schema"]


def test_nested_schema_violation_is_corrected(openai_transport):
    schema = {
        "type": "object",
        "properties": {
            "topics": {
                "type": "array",
                "items": {"type": "object", "properties": {"rating": {"maximum": 1}}},
            },
        },
    }
    fake = openai_transport(
        _reply('{"topics": [{"rating": 3}]}'),
        _reply('{"topics": [{"rating": 1}]}'),
    )
    with _client(fake, model="nested-schema") as client:
        result = _call(client, schema=schema)

    assert result == {"topics": [{"rating": 1}]}
    first, second = [entry["body"]["messages"] for entry in fake.requests]
    assert first == MESSAGES
    assert "maximum" in second[-1]["content"]
    assert _formats(fake) == ["json_schema", "json_schema"]


@pytest.mark.parametrize("content", ["{bad", '{"summary": NaN}', 'Infinity', '-Infinity'])
def test_invalid_json_gets_one_correction(openai_transport, content):
    fake = openai_transport(_reply(content), _reply())
    with _client(fake, model="syntax-correction", json_mode="prompt") as client:
        assert _call(client) == RESULT

    assert _formats(fake) == [None, None]
    first, second = [entry["body"]["messages"][-1]["content"] for entry in fake.requests]
    assert "invalid JSON" in second
    assert second.count(json.dumps(SCHEMA)) == 1
    assert first.startswith(MESSAGES[-1]["content"])


def test_role_check_failure_gets_one_correction(openai_transport):
    fake = openai_transport(_reply('{"summary": "too short"}'), _reply())
    with _client(fake, model="role-correction", role="judge") as client:
        assert _call(client, check=lambda value: value["summary"] == "Done") == RESULT

    second = fake.requests[1]["body"]["messages"]
    assert "role check" in second[-1]["content"]


def test_invalid_item_exhausts_correction_without_leaking_reply(
    openai_transport, monkeypatch, caplog,
):
    marker = "disposable-invalid-value"
    monkeypatch.setenv("MNV_FAKE_JSON_KEY", marker)
    bad = _reply(json.dumps({"summary": [marker * 50]}))
    fake = openai_transport(httpx.Response(400), bad, bad, _reply())
    with _client(fake, model="exhaustion", api_key_env="MNV_FAKE_JSON_KEY") as client:
        with pytest.raises(providers.ProviderError, match="summarize.*after one correction") as error:
            _call(client)
        assert _call(client) == RESULT

    assert _formats(fake) == ["json_schema", "json_object", "json_object", "json_object"]
    assert marker not in str(error.value)
    assert error.value.__context__ is None
    assert marker not in caplog.text
    assert marker not in str(fake.requests)
    correction = fake.requests[2]["body"]["messages"][-1]["content"]
    assert len(correction) < 256
    assert "type" in correction
    assert fake.requests[1]["body"]["messages"] == fake.requests[3]["body"]["messages"]


@pytest.mark.parametrize(
    "body",
    [b"invalid response", b"[]", b"{}", b'{"choices":[]}', b'{"choices":[{"message":{"content":null}}]}'],
)
def test_invalid_chat_envelope_does_not_consume_correction(openai_transport, body):
    fake = openai_transport(httpx.Response(200, content=body))
    with (
        _client(fake, model="invalid-envelope") as client,
        pytest.raises(providers.ProviderError, match="invalid (assistant )?response"),
    ):
        _call(client)

    assert len(fake.requests) == 1


def test_local_schema_references_resolve(openai_transport):
    schema = {
        "$ref": "#/$defs/result",
        "$defs": {"result": SCHEMA},
    }
    fake = openai_transport(_reply("{}"), _reply())
    with _client(fake, model="local-schema-reference") as client:
        assert _call(client, schema=schema) == RESULT
    assert len(fake.requests) == 2


def test_external_schema_references_fail_safely(openai_transport):
    schema = {"$ref": "https://schema.example.test/disposable-reference"}
    fake = openai_transport(_reply())
    with (
        _client(fake, model="external-schema-reference") as client,
        pytest.raises(providers.ProviderError, match="schema reference") as error,
    ):
        _call(client, schema=schema)

    assert "disposable-reference" not in str(error.value)
    assert len(fake.requests) == 1


@pytest.mark.parametrize(("constraint", "first", "expected", "calls"), [
    ({"maximum": 1}, "1.0000000000000001", 1, 2),
    ({"multipleOf": 0.01}, "0.07", Decimal("0.07"), 1),
    ({"type": "integer"}, "4.0", 4, 1),
    ({"multipleOf": 0.01}, "1e100", 10**100, 1),
])
def test_numeric_schema_uses_wire_precision(openai_transport, constraint, first, expected, calls):
    schema = {"properties": {"score": constraint}}
    fake = openai_transport(_reply('{"score":' + first + '}'), _reply('{"score":1}'))
    with _client(fake) as client:
        assert _call(client, schema=schema) == {"score": expected}
    assert len(fake.requests) == calls
    if calls == 2:
        assert "maximum" in fake.requests[1]["body"]["messages"][-1]["content"]


def test_role_checks_exact_probability(openai_transport):
    schema = {"properties": {"p_yes": {"type": "number"}}}
    fake = openai_transport(_reply('{"p_yes":1.0000000000000001}'), _reply('{"p_yes":0.5}'))
    with _client(fake) as client:
        result = _call(client, schema=schema, check=lambda reply: 0 <= reply["p_yes"] <= 1)

    assert result == {"p_yes": 0.5}
    assert len(fake.requests) == 2
    assert "role check" in fake.requests[1]["body"]["messages"][-1]["content"]


def test_returned_number_satisfies_exclusive_minimum(openai_transport):
    schema = {"properties": {"p_yes": {"type": "number", "exclusiveMinimum": 1}}}
    fake = openai_transport(_reply('{"p_yes":1.0000000000000001}'))
    with _client(fake) as client:
        result = _call(client, schema=schema)

    assert result["p_yes"] == Decimal("1.0000000000000001")
    assert len(fake.requests) == 1


def test_equivalent_large_integers_pass_on_first_reply(openai_transport):
    schema = {"properties": {"n": {"type": "integer", "minimum": 0}}}
    for token in ("1e309", "1" + "0" * 309):
        fake = openai_transport(_reply('{"n":' + token + '}'))
        with _client(fake) as client:
            assert _call(client, schema=schema) == {"n": 10**309}
        assert len(fake.requests) == 1


def test_large_number_gets_correction_for_object_schema(openai_transport):
    fake = openai_transport(_reply("1e999"), _reply())
    with _client(fake) as client:
        assert _call(client) == RESULT
    assert len(fake.requests) == 2
    assert "constraint (type)" in fake.requests[1]["body"]["messages"][-1]["content"]


def test_compact_integer_respects_digit_limit(openai_transport):
    limit = sys.get_int_max_str_digits() or sys.int_info.default_max_str_digits
    fake = openai_transport(_reply(f"1e{limit}"), _reply("7"))
    with _client(fake) as client:
        assert _call(client, schema={"type": "integer"}) == 7
    assert len(fake.requests) == 2
