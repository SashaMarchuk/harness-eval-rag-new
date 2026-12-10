"""Transport for roles configured with an OpenAI-compatible endpoint."""

import logging
import os
from collections.abc import Mapping, Sequence
from contextvars import ContextVar
from typing import Any

import httpx

from mnv.config import RoleConfig, provider_fields, redact_diagnostic

_provider_request = ContextVar("provider_request", default=False)


def _allow_http_log(_record: logging.LogRecord) -> bool:
    # HTTP wire logs can include untrusted response headers and reason phrases.
    return not _provider_request.get()


for _logger_name in (
    "httpx", "httpcore.connection", "httpcore.http11", "httpcore.http2",
    "httpcore.proxy", "httpcore.socks",
):
    logging.getLogger(_logger_name).addFilter(_allow_http_log)


class ProviderError(Exception):
    """A provider failure safe to report to the caller."""

    def __init__(self, message: str, *, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def _parse_url(value: str) -> httpx.URL | None:
    try:
        url = httpx.URL(value)
    except (httpx.InvalidURL, ValueError):
        return None
    if (
        url.scheme in {"http", "https"}
        and url.host
        and not (url.userinfo or url.query or url.fragment)
        and value == value.strip()
    ):
        return url
    return None


class OpenAIProvider:
    """Own one HTTP client for the lifetime of a configured role."""

    def __init__(
        self, role: str, config: RoleConfig, *, transport: httpx.BaseTransport | None = None
    ):
        self.role = role
        self._key_name = config.options.get("api_key_env")
        if config.provider != "openai":
            raise self._error("configuration", "expected an openai role")

        options = config.options
        fields = provider_fields(role, "openai")
        for name, field in fields.items():
            if (name in options or field.required) and not field.accepts(options.get(name)):
                raise self._error("configuration", f"invalid {name}")
        self.model = options["model"]
        url = _parse_url(options["base_url"])
        if url is None:
            raise self._error("configuration", "invalid base_url")
        self._client = httpx.Client(
            base_url=url,
            timeout=options.get("timeout_s", fields["timeout_s"].default),
            transport=transport,
            trust_env=False,
        )

    def __enter__(self):
        return self

    def __exit__(self, *_exc_info):
        self.close()

    def close(self) -> None:
        self._client.close()

    def _error(
        self, operation: str, detail: str, *, status_code: int | None = None
    ) -> ProviderError:
        secret = os.environ.get(self._key_name) if isinstance(self._key_name, str) else None
        message = f"{self.role} {operation}: {detail}"
        if secret:
            message = redact_diagnostic(message, {secret})
        return ProviderError(message, status_code=status_code)

    def post(self, operation: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Send JSON through the configured base URL and return an object."""
        if operation not in {"chat/completions", "embeddings"}:
            raise self._error("request", "unsupported operation")

        headers = {}
        if self._key_name is not None:
            key = os.environ.get(self._key_name)
            if not key:
                raise self._error(operation, f"missing environment variable {self._key_name}")
            headers["Authorization"] = f"Bearer {key}"

        token = _provider_request.set(True)
        try:
            response = self._client.post(
                operation, json={**payload, "model": self.model}, headers=headers
            )
        except (httpx.HTTPError, UnicodeError):
            response = None
        finally:
            _provider_request.reset(token)
        if response is None:
            raise self._error(operation, "request failed")
        if not response.is_success:
            raise self._error(
                operation, f"HTTP {response.status_code}", status_code=response.status_code
            )

        try:
            data = response.json()
        except (ValueError, RecursionError):
            data = None
        if not isinstance(data, dict):
            raise self._error(operation, "invalid response")
        return data

    def chat(
        self, messages: Sequence[Mapping[str, str]], *,
        response_format: Mapping[str, Any] | None = None,
    ) -> str:
        payload: dict[str, Any] = {"messages": list(messages)}
        if response_format is not None:
            payload["response_format"] = response_format
        data = self.post("chat/completions", payload)
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            content = None
        if not isinstance(content, str):
            raise self._error("chat/completions", "invalid assistant response")
        return content
