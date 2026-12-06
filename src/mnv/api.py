"""HTTP API over the saved index: search (API-001) and one meeting (API-002).

The requirement text lives in openspec/changes/add-web-ui/specs/api/spec.md.
"""

import re
from pathlib import Path

from fastapi import FastAPI, HTTPException

from mnv.index import DEFAULT_INDEX_DIR, FORMAT_VERSION
from mnv.search import Hit, SearchError, format_time, load_index, search

MEETING_NOT_FOUND = "meeting not found"

INDEX_UNAVAILABLE = "the search index is missing or unreadable; build it with: mnv index <folder>"
DEFAULT_K = 5
MAX_K = 20
BAD_QUERY = "q is required and must not be empty"
BAD_K = f"k must be a whole number from 1 to {MAX_K}"
# Only ASCII digits (\d also matches non-ASCII digits), at most 9, so int() never gets a huge string.
_K_RE = re.compile(r"[0-9]{1,9}")


def parse_k(raw: str | None) -> int:
    """Return the number of results to serve; anything but a whole number 1..MAX_K is a 400."""
    if raw is None:
        return DEFAULT_K
    if _K_RE.fullmatch(raw) is None or not 1 <= int(raw) <= MAX_K:
        raise HTTPException(status_code=400, detail=BAD_K)
    return int(raw)


def result_fields(hit: Hit, title: str | None) -> dict:
    """One search result with the six API-001 fields; a missing title is the meeting id."""
    return {
        "meeting_id": hit.meeting_id,
        "title": title or hit.meeting_id,
        "speaker": hit.speaker,
        "start_seconds": hit.start_seconds,
        "time": format_time(hit.start_seconds),
        "snippet": hit.snippet,
    }


def _format_utterance(row: dict) -> dict:
    speaker, start, text = row["speaker"], row["start_seconds"], row["text"]
    if not isinstance(speaker, str) or type(start) is not int or not isinstance(text, str):
        raise SearchError("invalid utterance fields")
    return {"speaker": speaker, "start_seconds": start, "time": format_time(start), "text": text}


def create_app(index_dir: Path = DEFAULT_INDEX_DIR) -> FastAPI:
    """Build the app. It never reads the disk here; the index is loaded on each request."""
    app = FastAPI(title="mnv API")

    @app.get("/api/search")
    def api_search(q: str | None = None, k: str | None = None) -> list[dict]:
        if q is None or not q.strip():
            raise HTTPException(status_code=400, detail=BAD_QUERY)
        limit = parse_k(k)
        try:
            index = load_index(index_dir)
            if index.get("version") != FORMAT_VERSION:
                raise SearchError("old index format")
            titles = {row["meeting_id"]: row.get("title") for row in index["meetings"]}
            hits = search(index, q, limit)
        except (
            SearchError,
            KeyError,
            TypeError,
            AttributeError,
            ValueError,
            ZeroDivisionError,
            IndexError,
        ):
            # Never forward the exception: its text can hold the path or the OS error.
            raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
        return [result_fields(hit, titles.get(hit.meeting_id)) for hit in hits]

    @app.get("/api/meetings/{meeting_id}")
    def api_meeting(meeting_id: str) -> dict:
        try:
            index = load_index(index_dir)
            if not isinstance(index, dict) or index.get("version") != FORMAT_VERSION:
                raise SearchError("unsupported index format")
            meetings = index["meetings"]
            if not isinstance(meetings, list):
                raise SearchError("invalid meeting list")
            for row in meetings:
                stored_id = row["meeting_id"]
                if not isinstance(stored_id, str):
                    raise SearchError("invalid meeting id")
                if stored_id != meeting_id:
                    continue
                title, utterances = row["title"], row["utterances"]
                if title is not None and not isinstance(title, str):
                    raise SearchError("invalid meeting title")
                if not isinstance(utterances, list):
                    raise SearchError("invalid utterance list")
                return {
                    "meeting_id": meeting_id,
                    "title": title or meeting_id,
                    "utterances": [_format_utterance(utterance) for utterance in utterances],
                }
        except (SearchError, KeyError, TypeError):
            # One fixed message: the SearchError text can hold the path and the OS error.
            raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
        raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)

    return app
