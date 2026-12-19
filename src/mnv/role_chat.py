"""Send a structured chat request through the provider assigned to a role."""

from collections.abc import Callable, Mapping, Sequence
from typing import Any

import httpx

from mnv.command_provider import CommandProvider
from mnv.config import ROLE_DEFAULTS, Config
from mnv.provider_json import chat_json, validated_json_reply
from mnv.providers import OpenAIProvider, ProviderError


def chat_role_json(
    config: Config,
    role: str,
    messages: Sequence[Mapping[str, str]],
    schema: Mapping[str, Any],
    *,
    check: Callable[[Any], bool] | None = None,
    transport: httpx.BaseTransport | None = None,
    before_attempt: Callable[[str], None] | None = None,
) -> Any:
    """Return a validated JSON reply from a configured chat role."""
    if role == "embed":
        raise ProviderError("embed is an embedding role and cannot be used for chat")
    if role not in ROLE_DEFAULTS:
        raise ProviderError("unknown chat role")
    declaration = config.models.get(role)
    if declaration is None or declaration.provider == "off":
        raise ProviderError(f"{role} chat role is off")
    if declaration.provider == "openai":
        with OpenAIProvider(role, declaration, transport=transport, before_attempt=before_attempt) as client:
            return chat_json(client, messages, schema, check=check)
    if declaration.provider == "command":
        client = CommandProvider(
            role, declaration, credential_names=config.diagnostic_credential_names,
            before_attempt=before_attempt,
        )
        return validated_json_reply(
            client.request, client.error, messages, schema,
            check=check, output_field=declaration.options.get("output_field"),
        )
    raise ProviderError(f"{role} chat role needs an openai or command provider")
