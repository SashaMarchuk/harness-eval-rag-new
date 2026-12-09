"""Read complete transcript rows and their immediate relationships."""

from contextlib import closing
from pathlib import Path

import duckdb

from mnv.store import StoreError, open_store_reader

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
_PARENTS = {"utterance": ("segment", "segment_id"), "segment": ("meeting", "meeting_id")}
_CHILDREN = {"meeting": ("segment", "segment_ids"), "segment": ("utterance", "utterance_ids")}


def _read_item(conn: duckdb.DuckDBPyConnection, layer: str, item_id: str) -> dict | None:
    cursor = conn.execute(_LOOKUPS[layer], [item_id])
    row = cursor.fetchone()
    if row is None:
        return None
    columns = (column[0] for column in cursor.description)
    return dict(zip(columns, row, strict=True), id=item_id, layer=layer)


def _read_related_item(conn: duckdb.DuckDBPyConnection, layer: str, item_id: str) -> dict:
    item = _read_item(conn, layer, item_id)
    if item is None:
        raise StoreError(f"stored relationship points to missing {layer}: {item_id}")
    return item


def fetch_payload(
    store_dir: Path, id: str, expand: str = "none", *, guarded: bool = False
) -> dict[str, object]:
    """Return the stored row and, optionally, its immediate parent or children."""
    if expand not in ("none", "parent", "children"):
        raise ValueError("invalid: expand must be none, parent or children")

    with closing(open_store_reader(store_dir, guarded=guarded)) as conn:
        matches = []
        for layer in _LOOKUPS:
            row = _read_item(conn, layer, id)
            if row is not None:
                matches.append(row)
        if not matches:
            raise LookupError(f"not found: {id}")
        if len(matches) > 1:
            raise ValueError(f"invalid: ambiguous id matches multiple layers: {id}")
        item = matches[0]
        layer = item["layer"]

        parent = None
        children = []
        if expand == "parent" and layer in _PARENTS:
            parent_layer, parent_key = _PARENTS[layer]
            parent = _read_related_item(conn, parent_layer, item[parent_key])
        if expand == "children" and layer in _CHILDREN:
            child_layer, child_key = _CHILDREN[layer]
            children = [
                _read_related_item(conn, child_layer, child_id) for child_id in item[child_key]
            ]
        return {"item": item, "parent": parent, "children": children}
