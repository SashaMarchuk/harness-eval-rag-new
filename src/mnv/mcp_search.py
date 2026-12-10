"""Project semantic search hits into MCP results."""

from pathlib import Path

from mnv.config import RoleConfig
from mnv.search import format_time
from mnv.semantic import semantic_search


def search_payload(
    store_dir: Path,
    query: str,
    layer: str = "all",
    limit: int = 5,
    meeting_id: str | None = None,
    *,
    guarded: bool = False,
    role: RoleConfig | None = None,
) -> dict[str, list[dict[str, object]]]:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("invalid: query must not be blank")
    if layer not in ("utterance", "segment", "meeting", "all"):
        raise ValueError("invalid: layer must be utterance, segment, meeting or all")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
        raise ValueError("invalid: limit must be a whole number from 1 to 20")

    results = []
    for hit in semantic_search(store_dir, query, layer, limit, meeting_id, guarded=guarded, role=role):
        item = {
            "id": hit.item_id,
            "layer": hit.layer,
            "meeting_id": hit.meeting_id,
            "score": hit.score,
            "start_seconds": hit.start_seconds,
            "start_time": format_time(hit.start_seconds),
            "parent_id": hit.parent_id,
            "text": hit.text[:300],
        }
        if hit.layer == "utterance":
            item["speaker"] = hit.speaker
        else:
            item["speakers"] = hit.speakers
        results.append(item)
    return {"results": results}
