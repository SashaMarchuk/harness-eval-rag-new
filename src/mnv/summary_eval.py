"""Evaluate enriched meeting summaries against gold points and transcript segments."""

from contextlib import closing

from mnv import role_contracts
from mnv.eval import EvalError
from mnv.find import open_find_store
from mnv.retrieval_eval import _nonempty


def valid_row(row):
    return (
        isinstance(row, dict) and _nonempty(row.get("meeting_id"))
        and isinstance(row.get("key_points"), list)
        and all(_nonempty(point) for point in row["key_points"])
    )


def meeting_store(stores, meeting_id):
    """Find exactly one meeting before reading its enrichment."""
    match = None
    for ref in stores:
        with closing(open_find_store(ref)) as conn:
            found = conn.execute("SELECT 1 FROM meetings WHERE meeting_id = ?", [meeting_id])
            if found.fetchone():
                if match is not None:
                    raise EvalError("ambiguous meeting id across stores")
                match = ref
    if match is None:
        raise EvalError("unknown meeting id")
    return match


def _summary(conn, meeting_id):
    if not conn.execute(
        "SELECT 1 FROM information_schema.tables "
        "WHERE table_schema='main' AND table_name='meeting_notes'"
    ).fetchone():
        return None
    row = conn.execute(
        "SELECT summary FROM meeting_notes WHERE meeting_id = ?", [meeting_id]
    ).fetchone()
    return row[0] if row else None


def score_row(row, config, stores, positions):
    meeting_id = row["meeting_id"]
    with closing(open_find_store(meeting_store(stores, meeting_id))) as conn:
        summary = _summary(conn, meeting_id)
        points = row["key_points"]
        coverage = None
        if summary is not None and points:
            expressed = sum(
                role_contracts.judge("expressed", point, [summary], config=config)["verdict"] == 1
                for point in points
            )
            coverage = expressed / len(points)
        return {"coverage": coverage}
