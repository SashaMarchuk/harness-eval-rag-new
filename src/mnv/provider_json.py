"""Negotiate structured output for an OpenAI-compatible chat role."""

import json
from collections.abc import Mapping, Sequence
from threading import Lock
from typing import Any

from mnv.providers import OpenAIProvider, ProviderError

_MODES = ("json_schema", "json_object", "prompt")
_supported_modes: dict[tuple[str, str, str], int] = {}
_mode_lock = Lock()


def _with_instruction(
    messages: Sequence[Mapping[str, str]], instruction: str,
) -> list[Mapping[str, str]]:
    result = list(messages)
    if result and result[-1]["role"] == "user":
        result[-1] = {**result[-1], "content": f"{result[-1]['content']}\n\n{instruction}"}
    else:
        result.append({"role": "user", "content": instruction})
    return result


def _request(
    client: OpenAIProvider, messages: Sequence[Mapping[str, str]], schema: Mapping[str, Any],
) -> str:
    key = (client.base_url, client.model, client.role)
    auto = client.json_mode == "auto"
    start = _MODES.index("prompt")
    if auto:
        with _mode_lock:
            start = _supported_modes.get(key, 0)

    for index in range(start, len(_MODES)):
        mode = _MODES[index]
        try:
            if mode == "json_schema":
                content = client.chat(messages, response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "response", "schema": dict(schema)},
                })
            elif mode == "json_object":
                content = client.chat(
                    _with_instruction(messages, "Reply with a JSON object."),
                    response_format={"type": "json_object"},
                )
            else:
                instruction = f"Reply with JSON matching this schema:\n{json.dumps(dict(schema))}"
                content = client.chat(_with_instruction(messages, instruction))
        except ProviderError as error:
            if error.status_code != 400 or mode == "prompt":
                raise
            continue

        if auto:
            with _mode_lock:
                # An in-flight response may arrive after another call falls back.
                _supported_modes[key] = max(index, _supported_modes.get(key, 0))
        return content

    raise AssertionError("no response format attempted")


def chat_json(
    client: OpenAIProvider, messages: Sequence[Mapping[str, str]], schema: Mapping[str, Any],
) -> Any:
    """Request a JSON reply using the configured chat role."""
    return json.loads(_request(client, messages, schema))
