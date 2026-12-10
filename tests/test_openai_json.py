import json
from copy import deepcopy
from importlib.util import find_spec

import httpx
import pytest

from mnv import providers
from mnv.config import RoleConfig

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
    assert find_spec("mnv.provider_json") is not None, "the configured chat role needs a structured call"
    from mnv.provider_json import chat_json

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
    assert "JSON" in json.dumps(fake.requests[1]["body"]["messages"])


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
    with _client(fake, model=f"format-http-{status}", max_retries=0) as client:
        with pytest.raises(providers.ProviderError) as error:
            _call(client)

    assert error.value.status_code == status
    assert _formats(fake) == ["json_schema"]
