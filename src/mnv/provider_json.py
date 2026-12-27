"""Negotiate and validate structured replies for chat roles."""

import json
import sys
from collections.abc import Callable, Mapping, Sequence
from decimal import MAX_EMAX, MAX_PREC, MIN_EMIN, Decimal, InvalidOperation, localcontext
from threading import Lock
from typing import Any, Never

from jsonschema.exceptions import SchemaError, ValidationError
from jsonschema.protocols import Validator
from jsonschema.validators import validator_for
from referencing import Registry
from referencing.exceptions import Unresolvable

from mnv.diagnostics import Diagnostic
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


def with_schema_instruction(
    messages: Sequence[Mapping[str, str]], serialized_schema: str,
) -> list[Mapping[str, str]]:
    return _with_instruction(messages, f"Reply with JSON matching this schema:\n{serialized_schema}")


def request_json(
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
            else:
                content = client.chat(
                    with_schema_instruction(messages, json.dumps(dict(schema))),
                    response_format={"type": "json_object"} if mode == "json_object" else None,
                )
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


def _exact_number(value: str) -> Decimal | int:
    number = Decimal(value)
    if number != number.to_integral_value():
        return number
    # Bound expansion of compact exponents just as for plain integer tokens.
    digit_limit = sys.get_int_max_str_digits() or sys.int_info.default_max_str_digits
    if number and number.adjusted() >= digit_limit:
        raise ValueError("integer exceeds digit limit")
    return int(number)


def _validate(
    content: str | bytes, validator: Validator, check: Callable[[Any], bool] | None,
    output_path: Sequence[str],
) -> tuple[Any, str | None]:
    try:
        if isinstance(content, bytes):
            content = content.decode("utf-8")
        result = json.loads(content, parse_constant=_reject_constant, parse_float=_exact_number)
    except UnicodeDecodeError:
        return None, "reply could not be decoded as UTF-8"
    except (ValueError, InvalidOperation, RecursionError):
        return None, "invalid JSON"

    for key in output_path:
        if not isinstance(result, dict) or key not in result:
            return None, "missing or invalid output field"
        result = result[key]

    try:
        # multipleOf uses a remainder. Avoid rounding it to the ambient Decimal precision.
        with localcontext(prec=MAX_PREC, Emax=MAX_EMAX, Emin=MIN_EMIN):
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


def validated_json_reply(
    request: Callable[[Sequence[Mapping[str, str]], Mapping[str, Any]], str | bytes],
    error: Callable[[str], ProviderError],
    messages: Sequence[Mapping[str, str]],
    schema: Mapping[str, Any],
    *,
    check: Callable[[Any], bool] | None = None,
    output_field: str | None = None,
) -> Any:
    """Return the value that passed schema validation and the optional role check.

    A dotted output field selects an object member before validation.
    Fractional JSON numbers are Decimals so the caller receives their wire precision.
    A role check returns False to request correction.
    """
    schema = dict(schema)
    validation_failed = False
    try:
        validator_class = validator_for(schema)
        validator_class.check_schema(schema)
    except (SchemaError, RecursionError):
        validation_failed = True
    if validation_failed:
        raise error(Diagnostic("invalid caller JSON Schema"))
    # With no retrieval callback, references must resolve from local schema resources.
    exact_schema = json.loads(json.dumps(schema), parse_float=_exact_number)
    validator = validator_class(exact_schema, registry=Registry())

    output_path = output_field.split(".") if output_field is not None else ()
    request_messages = messages
    for attempt in range(2):
        content = request(request_messages, schema)
        unresolved = False
        try:
            result, detail = _validate(content, validator, check, output_path)
        except Unresolvable:
            unresolved = True
        if unresolved:
            raise error(Diagnostic("unresolvable schema reference"))
        if detail is None:
            return result
        if attempt == 0:
            request_messages = _with_instruction(
                messages, f"Correct the previous JSON reply ({detail}).",
            )

    raise error(Diagnostic("invalid structured reply after one correction ({})", Diagnostic(detail)))


def chat_json(
    client: OpenAIProvider,
    messages: Sequence[Mapping[str, str]],
    schema: Mapping[str, Any],
    *,
    check: Callable[[Any], bool] | None = None,
) -> Any:
    """Return the validated JSON value from an OpenAI-compatible chat role."""
    return validated_json_reply(
        lambda outgoing, schema: request_json(client, outgoing, schema),
        lambda detail: client.error("chat/completions", detail),
        messages, schema, check=check,
    )
