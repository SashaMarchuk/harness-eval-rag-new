"""HTTP API over the saved index (API-002 meeting endpoint).

The requirement text lives in openspec/changes/add-web-ui/specs/api/spec.md.
"""

from pathlib import Path

from fastapi import FastAPI

from mnv.index import DEFAULT_INDEX_DIR
from mnv.search import format_time, load_index


def create_app(index_dir: Path = DEFAULT_INDEX_DIR) -> FastAPI:
    """Build the app; the index is read on every request, never at import time."""
    app = FastAPI(title="mnv API")

    @app.get("/api/meetings/{meeting_id}")
    def api_meeting(meeting_id: str) -> dict:
        index = load_index(index_dir)
        row = next(r for r in index["meetings"] if r["meeting_id"] == meeting_id)
        return {
            "meeting_id": meeting_id,
            "title": row["title"],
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

    return app
