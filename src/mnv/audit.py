"""Append CLI and shared HTTP metadata to the local audit stream (ACC-005)."""

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic
from typing import TYPE_CHECKING
from uuid import uuid4

if TYPE_CHECKING:
    from fastapi import Request, Response

    from mnv.config import Config

from mnv.path_checks import child


def _append(data_dir: Path, record: dict) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    with child(data_dir, "audit.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record) + "\n")


def audit_change(data_dir: Path, command: str, target: str) -> None:
    _append(data_dir, {"actor": "cli", "command": command, "target": target})


def _safe(value: str) -> str:
    # A caller can also paste a credential into a tool argument.
    return re.sub(r"mnv_[A-Za-z0-9_-]+", "[redacted]", value)


async def audit_request(request: "Request", call_next, config: "Config") -> "Response":
    """Finalize once, including early denials and tool errors carried in HTTP 200."""
    started = monotonic()
    timestamp = datetime.now(UTC).isoformat()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        state = request.state
        identity = getattr(state, "identity", None)
        requested = getattr(state, "requested_collections", None)
        effective = getattr(state, "effective_collections", None)
        if effective is None:
            effective = [
                ref.collection for ref in getattr(state, "stores", ())
                if requested is None or ref.collection in requested
            ]
        outcome = "ok"
        if status in (401, 403, 429):
            outcome = "denied"
        elif status >= 400 or getattr(state, "tool_error", False):
            outcome = "error"
        record = {
            "time": timestamp,
            "request_id": uuid4().hex,
            "key_hint": identity.hint if identity else None,
            "user": _safe(identity.user) if identity else None,
            "endpoint": request.scope["path"] if request.scope["path"] in {"/mcp", "/api/ask"} else "unknown",
            "tool": _safe(getattr(state, "tool", "") or "") or None,
            "requested_collections": [_safe(name) for name in requested or []],
            "effective_collections": [_safe(name) for name in effective],
            "result_count": getattr(state, "result_count", 0),
            "outcome": outcome,
            "latency_ms": round((monotonic() - started) * 1000, 3),
        }
        if config.audit.log_queries and isinstance(getattr(state, "query", None), str):
            record["query"] = _safe(state.query)
        _append(config.data_dir, record)
