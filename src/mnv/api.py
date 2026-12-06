"""HTTP API over the saved index (API-002 meeting endpoint).

The requirement text lives in openspec/changes/add-web-ui/specs/api/spec.md.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException

from mnv.index import DEFAULT_INDEX_DIR, FORMAT_VERSION
from mnv.search import SearchError, format_time, load_index

MEETING_NOT_FOUND = "meeting not found"
INDEX_UNAVAILABLE = "the search index is missing or unreadable; build it with: mnv index <folder>"


def create_app(index_dir: Path = DEFAULT_INDEX_DIR) -> FastAPI:
    """Build the app; the index is read on every request, never at import time."""
    app = FastAPI(title="mnv API")

    @app.get("/api/meetings/{meeting_id}")
    def api_meeting(meeting_id: str) -> dict:
        try:
            index = load_index(index_dir)
            if index.get("version") != FORMAT_VERSION:
                raise SearchError("old index format")
            row = next((r for r in index["meetings"] if r["meeting_id"] == meeting_id), None)
            response = None
            if row is not None:
                response = {
                    "meeting_id": meeting_id,
                    # The index keeps the raw title; None and "" fall back to the meeting id.
                    "title": row["title"] or row["meeting_id"],
                    "utterances": [
                        {
                            "speaker": u["speaker"],
                            "start_seconds": u["start_seconds"],
                            "time": format_time(int(u["start_seconds"])),
                            "text": u["text"],
                        }
                        for u in row["utterances"]
                    ],
                }
        except (SearchError, KeyError, TypeError, AttributeError, ValueError, IndexError):
            # One fixed message: the SearchError text can hold the path and the OS error.
            raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
        if response is None:
            # A fixed text; the id is never echoed back. Raised after the try, so a bad
            # index never turns into a 404.
            raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)
        return response

    return app
