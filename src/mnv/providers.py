"""Transport for roles configured with an OpenAI-compatible endpoint."""

import logging
import os
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from contextvars import ContextVar
from datetime import UTC
from decimal import Decimal, InvalidOperation
from email.utils import parsedate_to_datetime
from threading import BoundedSemaphore, Lock
from typing import Any
from weakref import WeakValueDictionary

import httpx

from mnv.config import RoleConfig, provider_fields, redact_diagnostic
from mnv.diagnostics import Diagnostic
from mnv.read_budget import current_budget

_provider_request = ContextVar("provider_request", default=False)


_role_limits: WeakValueDictionary[tuple, BoundedSemaphore] = WeakValueDictionary()
_role_limits_lock = Lock()


def role_slots(role: str, config: RoleConfig) -> BoundedSemaphore:
    """Return the process's shared request budget for a configured OpenAI role."""
    options = config.options
    limit = options.get("max_concurrency", provider_fields(role, "openai")["max_concurrency"].default)
    url = _parse_url(options["base_url"])
    # Clients own their connections, but concurrent users of one role share its budget.
    key = (role, str(url).rstrip("/"), options["model"], limit)
    with _role_limits_lock:
        slots = _role_limits.get(key)
        if slots is None:
            slots = BoundedSemaphore(limit)
            _role_limits[key] = slots
        return slots


def _embedding_integer(token: str) -> int | Decimal:
    # Keep ordinary integers (including row indices) and avoid large base-10 int conversions.
    if len(token) > sys.int_info.str_digits_check_threshold:
        return Decimal(token)
    return int(token)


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

    def __init__(self, message: str, *, status_code: int | None = None,
                 exit_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.exit_code = exit_code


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


def _retry_delay(header: str, backoff: int, now: Callable[[], float]) -> int | float:
    header = header.strip()
    if header.isascii() and header.isdigit():
        seconds = header.lstrip("0")
        # More than two significant digits always exceeds the cap.
        return 60 if len(seconds) > 2 else min(60, int(seconds or "0"))
    try:
        date = parsedate_to_datetime(header)
        if date.tzinfo is None:
            date = date.replace(tzinfo=UTC)
        return max(0, min(60, date.timestamp() - now()))
    except (ValueError, OverflowError, OSError):
        return backoff


class OpenAIProvider:
    """Own one HTTP client for the lifetime of a configured role."""

    def __init__(
        self,
        role: str,
        config: RoleConfig,
        *,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        wall_time: Callable[[], float] = time.time,
        before_attempt: Callable[[str], None] | None = None,
    ):
        self.role = role
        self._before_attempt = before_attempt
        self._key_name = config.options.get("api_key_env")
        if config.provider != "openai":
            raise self.error("configuration", Diagnostic("expected an openai role"))

        options = config.options
        fields = provider_fields(role, "openai")
        for name, field in fields.items():
            if (name in options or field.required) and not field.accepts(options.get(name)):
                raise self.error("configuration", Diagnostic("invalid {}", Diagnostic(name)))
        self.model = options["model"]
        url = _parse_url(options["base_url"])
        if url is None:
            raise self.error("configuration", Diagnostic("invalid base_url"))
        self.json_mode = options.get("json_mode", "auto")
        self._sleep = sleep
        self._wall_time = wall_time
        self._max_retries = options.get("max_retries", fields["max_retries"].default)
        self._slots = role_slots(role, config)
        self._client = httpx.Client(
            base_url=url,
            headers={"Accept": "application/json"},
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

    @property
    def base_url(self) -> str:
        return str(self._client.base_url)

    def error(
        self, operation: str, detail: str, *, status_code: int | None = None
    ) -> ProviderError:
        """Build a safe operation error from trusted diagnostic text."""
        secret = os.environ.get(self._key_name) if isinstance(self._key_name, str) else None
        if secret:
            if isinstance(detail, Diagnostic):
                detail = detail.redact_fields(lambda field: redact_diagnostic(field, {secret}))
            else:
                detail = redact_diagnostic(detail, {secret})
        message = Diagnostic("{} {}: {}", Diagnostic(self.role), Diagnostic(operation), detail)
        return ProviderError(message, status_code=status_code)

    def post(self, operation: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        """Send JSON through the configured base URL and return an object."""
        if operation not in {"chat/completions", "embeddings"}:
            raise self.error("request", Diagnostic("unsupported operation"))

        headers = {}
        if self._key_name is not None:
            key = os.environ.get(self._key_name)
            if not key:
                raise self.error(operation, Diagnostic("missing environment variable {}", self._key_name))
            headers["Authorization"] = f"Bearer {key}"

        body = {**payload, "model": self.model}
        retries = 0
        while True:
            response, timed_out = self._send(operation, body, headers)
            if response is None:
                status = None
                detail = Diagnostic("request timed out" if timed_out else "request failed")
                retryable = timed_out
            else:
                status = response.status_code
                if response.is_success:
                    return self._decode(operation, response)
                detail = Diagnostic("HTTP {}", status)
                retryable = status == 429 or 500 <= status < 600

            if not retryable or retries == self._max_retries:
                raise self.error(operation, detail, status_code=status)

            retry_after = response.headers.get("Retry-After", "") if response is not None else ""
            delay = _retry_delay(retry_after, 2 ** retries, self._wall_time)
            budget = current_budget.get()
            if budget is None:
                self._sleep(delay)
            elif budget.cancelled.wait(min(delay, budget.remaining())):
                raise TimeoutError
            retries += 1

    def _send(
        self, operation: str, body: dict[str, Any], headers: dict[str, str]
    ) -> tuple[httpx.Response | None, bool]:
        token = _provider_request.set(True)
        try:
            budget = current_budget.get()
            if not self._slots.acquire(timeout=budget.remaining() if budget else None):
                raise TimeoutError
            try:
                if self._before_attempt is not None and operation == "chat/completions":
                    self._before_attempt("\n\n".join(message["content"] for message in body["messages"]))
                if budget is not None:
                    remaining = budget.remaining()
                    timeout = min(remaining, self._client.timeout.read)
                    return self._client.post(operation, json=body, headers=headers, timeout=timeout), False
                return self._client.post(operation, json=body, headers=headers), False
            finally:
                self._slots.release()
        except httpx.TimeoutException:
            return None, True
        except (httpx.HTTPError, UnicodeError):
            return None, False
        finally:
            _provider_request.reset(token)

    def _decode(self, operation: str, response: httpx.Response) -> dict[str, Any]:
        try:
            if operation == "embeddings":
                data = response.json(
                    parse_int=_embedding_integer, parse_float=Decimal, parse_constant=Decimal,
                )
            else:
                data = response.json()
        except (ValueError, RecursionError, InvalidOperation):
            data = None
        if not isinstance(data, dict):
            raise self.error(operation, Diagnostic("invalid response"))
        return data

    def chat(
        self, messages: Sequence[Mapping[str, str]], *,
        response_format: Mapping[str, Any] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        payload: dict[str, Any] = {"messages": list(messages)}
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if response_format is not None:
            payload["response_format"] = response_format
        data = self.post("chat/completions", payload)
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            content = None
        if not isinstance(content, str):
            raise self.error("chat/completions", Diagnostic("invalid assistant response"))
        return content
