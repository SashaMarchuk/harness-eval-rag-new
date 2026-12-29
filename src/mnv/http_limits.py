"""Per-key admission and size limits for shared MCP responses."""

import json
from collections import deque
from time import monotonic

from mcp.types import CallToolResult, TextContent


class RateWindow:
    """One instance per single-worker app. Admission runs on its event loop."""

    def __init__(self, limit: int | None):
        self.limit = limit
        self.calls: dict[int, deque[float]] = {}
        self.cleanup_at = 0.0

    def admit(self, key_id: int) -> bool:
        if self.limit is None:
            return True
        now = monotonic()
        if now >= self.cleanup_at:
            self.calls = {k: q for k, q in self.calls.items() if q[-1] > now - 60}
            self.cleanup_at = now + 60
        calls = self.calls.setdefault(key_id, deque())
        while calls and calls[0] <= now - 60:
            calls.popleft()
        if len(calls) >= self.limit:
            return False
        calls.append(now)
        return True


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _fits(result, request_id, limit):
    overhead = len(_json({"jsonrpc": "2.0", "id": request_id, "result": {}})) - 2
    wire = result.model_dump_json(by_alias=True, exclude_none=True)
    return len(wire) + overhead <= limit


def bounded_error(message, request_id, limit):
    result = CallToolResult(content=[TextContent(type="text", text=message)], is_error=True)
    if not _fits(result, request_id, limit):
        result.content[0].text = "truncated"
    return result


def bounded_result(data, limits, request_id, state):
    """Budget both SDK representations and the JSON-RPC envelope together."""
    def encode():
        result = CallToolResult(
            content=[TextContent(type="text", text=_json(data))], structured_content=data.copy(),
        )
        if _fits(result, request_id, limits.max_response_chars):
            return result
        return None

    for field in ("collections", "children", "neighbours"):
        if len(data.get(field, [])) > limits.max_results:
            data[field] = data[field][:limits.max_results]
            data["truncated"] = True
    result = encode()
    if result is not None:
        return result

    data["truncated"] = True
    # Drop complete rows first. A shortened page must resume at its actual end.
    for field in ("results", "collections", "children", "neighbours"):
        rows = data.get(field, [])
        minimum = 1 if field == "results" else 0
        if len(rows) <= minimum:
            continue
        low, high = minimum, len(rows) - 1
        best = None
        while low <= high:
            size = (low + high) // 2
            data[field] = rows[:size]
            if field == "results":
                data["next_cursor"] = state.cursor_for(size)
            candidate = encode()
            if candidate is None:
                high = size - 1
            else:
                best = candidate
                low = size + 1
        if best is not None:
            return best

    # Preserve citations for a single large transcript whenever they fit.
    if "parent" in data:
        data["parent"] = None
    item = data["results"][0] if data.get("results") else data.get("item")
    if item:
        # Keep the complete hit in structured content when only its second copy
        # exceeds the budget. Text clients still get the citation and cursor.
        if len(data.get("results", [])) == 1 and item.get("citation") and item.get("untrusted_text"):
            preview = {**item, "untrusted_text": item["untrusted_text"][:160]}
            result = CallToolResult(
                content=[TextContent(type="text", text=_json({**data, "results": [preview]}))],
                structured_content=data.copy(),
            )
            if _fits(result, request_id, limits.max_response_chars):
                return result
        citation = item.get("citation")
        if citation and "text_original" in citation:
            # Keep both languages and the cursor when the two SDK copies
            # exceed the budget. Shorten the duplicated fields together.
            # Keep the full citation if shortening the surrounding window suffices.
            for row, fields in (
                (item, ("untrusted_text", "text", "text_original", "source_text")),
                (citation, ("text", "text_original", "snippet")),
            ):
                width = max(len(row.get(field, "")) for field in fields)
                while width > 1:
                    width //= 2
                    for field in fields:
                        if field in row:
                            row[field] = row[field][:width]
                    result = encode()
                    if result is not None:
                        return result
        for field in ("untrusted_text", "what", "title"):
            if isinstance(item.get(field), str):
                while item[field]:
                    item[field] = item[field][:len(item[field]) // 2]
                    result = encode()
                    if result is not None:
                        return result
    data = {"truncated": True}
    return encode() or CallToolResult(content=[TextContent(type="text", text="truncated")])
