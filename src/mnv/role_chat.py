"""Send a structured chat request through the provider assigned to a role."""

import base64
import hashlib
import json
import os
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any

import httpx

from mnv.command_provider import CommandProvider
from mnv.config import ROLE_DEFAULTS, Config, contains_credential, credential_values
from mnv.diagnostics import Diagnostic
from mnv.path_checks import child
from mnv.provider_json import request_json, validated_json_reply
from mnv.providers import OpenAIProvider, ProviderError

RECORDING_FILE = "replies.jsonl"


def replay_key(role: str, model: str | Sequence[str], messages: Sequence[Mapping[str, str]]) -> str:
    prompt = json.dumps(
        [role, model, messages], ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate replay field")
    return fields


def _contains_reply_credential(content: str, secrets: set[str]) -> bool:
    if contains_credential(content, secrets):
        return True
    # Inspect each string independently, including overwritten fields and keys.
    start = content.find('"')
    while start != -1:
        try:
            value, end = json.decoder.scanstring(content, start + 1)
        except ValueError:
            raise ReplayError(Diagnostic("cannot verify replay reply for credentials")) from None
        if contains_credential(value, secrets):
            return True
        start = content.find('"', end)
    return False


class ReplayError(ProviderError):
    """A recording failure that must reach the caller even for optional roles."""


class Recording:
    def __init__(self, directory: Path, record: bool):
        self.path = child(directory, RECORDING_FILE)
        self.record = record
        self.replies: dict[str, str | bytes] = {}
        try:
            with self.path.open("rb") as source:
                for number, line in enumerate(source, 1):
                    try:
                        entry = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_fields)
                        key, reply = entry["key"], entry["reply"]
                        if set(entry) != {"key", "reply"} or not re.fullmatch("[0-9a-f]{64}", key):
                            raise ValueError
                        if isinstance(reply, dict) and set(reply) == {"base64"}:
                            reply = base64.b64decode(reply["base64"], validate=True)
                        elif not isinstance(reply, str):
                            raise ValueError
                        else:
                            reply.encode("utf-8")
                        if key in self.replies and self.replies[key] != reply:
                            raise ValueError
                        self.replies[key] = reply
                    except (KeyError, TypeError, ValueError, RecursionError):
                        raise ProviderError(Diagnostic("invalid replay line {}", number)) from None
        except FileNotFoundError:
            pass
        except OSError:
            raise ProviderError(Diagnostic("cannot read replay replies")) from None

    def lookup(self, role: str, key: str) -> str | bytes | None:
        if key not in self.replies and not self.record:
            raise ReplayError(Diagnostic("{} replay miss: {}", Diagnostic(role), key))
        return self.replies.get(key)

    def save(self, key: str, reply: str | bytes, config: Config, *, plain_text=False) -> None:
        if isinstance(reply, str):
            try:
                reply.encode("utf-8")
            except UnicodeEncodeError:
                raise ReplayError(Diagnostic("cannot record a non-UTF-8 reply")) from None
        secrets = credential_values(config.diagnostic_credential_names, os.environ)
        content = reply.decode("utf-8", errors="replace") if isinstance(reply, bytes) else reply
        check = contains_credential if plain_text else _contains_reply_credential
        if secrets and check(content, secrets):
            raise ReplayError(Diagnostic("cannot record a reply containing a credential"))
        stored = reply if isinstance(reply, str) else {
            "base64": base64.b64encode(reply).decode("ascii")
        }
        line = json.dumps({"key": key, "reply": stored}, ensure_ascii=True)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a+b") as stream:
                if stream.tell():
                    stream.seek(-1, os.SEEK_END)
                    if stream.read(1) != b"\n":
                        stream.write(b"\n")
                stream.write(line.encode("ascii") + b"\n")
        except OSError:
            raise ReplayError(Diagnostic("cannot write replay replies")) from None
        self.replies[key] = reply


_active: ContextVar[Recording | None] = ContextVar("replay", default=None)


def active_recording() -> Recording | None:
    return _active.get()


@contextmanager
def replay(directory: Path | None, record: bool = False) -> Iterator[None]:
    if directory is None and record:
        raise ProviderError(Diagnostic("--record requires --replay DIR"))
    token = _active.set(Recording(directory, record) if directory is not None else None)
    try:
        yield
    finally:
        _active.reset(token)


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
        raise ProviderError(Diagnostic("embed is an embedding role and cannot be used for chat"))
    if role not in ROLE_DEFAULTS:
        raise ProviderError(Diagnostic("unknown chat role"))
    declaration = config.models.get(role)
    if declaration is None or declaration.provider == "off":
        raise ProviderError(Diagnostic("{} chat role is off", Diagnostic(role)))
    if declaration.provider not in ("openai", "command"):
        raise ProviderError(Diagnostic("{} chat role needs an openai or command provider", Diagnostic(role)))
    cache = active_recording()
    options = declaration.options
    command = declaration.provider == "command"
    with ExitStack() as stack:
        client = None

        def request(outgoing, schema):
            nonlocal client
            if cache is not None:
                model = options["argv" if command else "model"]
                key = replay_key(role, model, outgoing)
                recorded = cache.lookup(role, key)
                if recorded is not None:
                    return recorded
            if command:
                if client is None:
                    client = CommandProvider(
                        role, declaration, credential_names=config.diagnostic_credential_names,
                        before_attempt=before_attempt,
                    )
                reply = client.request(outgoing, schema)
            else:
                if client is None:
                    client = stack.enter_context(OpenAIProvider(
                        role, declaration, transport=transport, before_attempt=before_attempt,
                    ))
                reply = request_json(client, outgoing, schema)
            if cache is not None:
                cache.save(key, reply, config)
            return reply

        def error(detail):
            if client is None:
                return ProviderError(Diagnostic("{}: {}", Diagnostic(role), detail))
            if command:
                return client.error(detail)
            return client.error("chat/completions", detail)

        return validated_json_reply(
            request, error, messages, schema,
            check=check, output_field=options.get("output_field") if command else None,
        )
