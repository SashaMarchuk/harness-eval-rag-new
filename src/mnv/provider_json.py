"""Negotiate structured output for an OpenAI-compatible chat role."""

import json
import math
from collections.abc import Callable, Mapping, Sequence
from threading import Lock
from typing import Any, Never

from jsonschema.exceptions import SchemaError, ValidationError
from jsonschema.protocols import Validator
from jsonschema.validators import validator_for
from referencing import Registry
from referencing.exceptions import Unresolvable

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


def _reject_constant(_value: str) -> Never:
    raise ValueError("invalid JSON number")


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("invalid JSON number")
    return number


def _validate(
    content: str, validator: Validator, check: Callable[[Any], bool] | None,
) -> tuple[Any, str | None]:
    try:
        result = json.loads(content, parse_constant=_reject_constant, parse_float=_finite_float)
    except (ValueError, RecursionError):
        return None, "invalid JSON"

    try:
        validator.validate(result)
    except ValidationError as error:
        # ValidationError.message can include the entire reply or a private field name.
        # Only send the validator's built-in keyword as a correction detail.
        keyword = error.validator
        if isinstance(keyword, str) and len(keyword) <= 32 and keyword in validator.VALIDATORS:
            return None, f"JSON Schema constraint ({keyword}) failed"
        return None, "JSON Schema validation failed"
    except RecursionError:
        return None, "JSON Schema validation exceeded the nesting limit"

    if check is not None and not check(result):
        return None, "role check failed"
    return result, None


def chat_json(
    client: OpenAIProvider,
    messages: Sequence[Mapping[str, str]],
    schema: Mapping[str, Any],
    *,
    check: Callable[[Any], bool] | None = None,
) -> Any:
    """Return a schema-valid reply. A role check returns False to request correction."""
    schema = dict(schema)
    validation_failed = False
    try:
        validator_class = validator_for(schema)
        validator_class.check_schema(schema)
    except (SchemaError, RecursionError):
        validation_failed = True
    if validation_failed:
        raise client.error("chat/completions", "invalid caller JSON Schema")
    # With no retrieval callback, references must resolve from local schema resources.
    validator = validator_class(schema, registry=Registry())

    request_messages = messages
    for attempt in range(2):
        content = _request(client, request_messages, schema)
        unresolved = False
        try:
            result, detail = _validate(content, validator, check)
        except Unresolvable:
            unresolved = True
        if unresolved:
            raise client.error("chat/completions", "unresolvable schema reference")
        if detail is None:
            return result
        if attempt == 0:
            request_messages = _with_instruction(
                messages, f"The previous reply failed validation ({detail}). Reply with corrected JSON.",
            )

    raise client.error("chat/completions", f"invalid structured reply after one correction ({detail})")
