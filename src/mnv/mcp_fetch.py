"""Read complete transcript rows and their immediate relationships."""

from contextlib import closing
from pathlib import Path

import duckdb

from mnv.store import STORE_FILE

_LOOKUPS = {
    "meeting": """
        SELECT meeting_id, title, date, participants, duration_seconds, summary,
               segment_ids, source_file, source_sha256
        FROM meetings WHERE meeting_id = ?
    """,
    "segment": """
        SELECT segment_id, meeting_id, position, start_seconds, last_start_seconds,
               speakers, utterance_ids, text
        FROM segments WHERE segment_id = ?
    """,
    "utterance": """
        SELECT utterance_id, meeting_id, segment_id, position, speaker, start_seconds, text
        FROM utterances WHERE utterance_id = ?
    """,
}


def _read_item(conn, layer, item_id):
    cursor = conn.execute(_LOOKUPS[layer], [item_id])
    row = cursor.fetchone()
    if row is None:
        return None
    columns = (column[0] for column in cursor.description)
    return dict(zip(columns, row, strict=True), id=item_id, layer=layer)


def fetch_payload(store_dir: Path, id: str, expand: str = "none") -> dict[str, object]:
    """Return the stored row identified by its native primary key."""
    if expand not in ("none", "parent", "children"):
        raise ValueError("invalid: expand must be none, parent or children")

    with closing(duckdb.connect(str(store_dir / STORE_FILE), read_only=True)) as conn:
        for layer in _LOOKUPS:
            item = _read_item(conn, layer, id)
            if item is not None:
                return {"item": item, "parent": None, "children": []}
        raise LookupError(f"not found: {id}")
