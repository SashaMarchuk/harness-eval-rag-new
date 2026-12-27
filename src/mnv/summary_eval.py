"""Evaluate enriched meeting summaries against gold points and transcript segments."""

import re
from contextlib import closing

from mnv import role_contracts
from mnv.diagnostics import Diagnostic
from mnv.eval import EvalError
from mnv.find import open_find_store
from mnv.retrieval_eval import _nonempty, submitted_queries
from mnv.semantic import open_store_embedder, rank_vector, read_stored_embedder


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
                    raise EvalError(Diagnostic("ambiguous meeting id across stores"))
                match = ref
    if match is None:
        raise EvalError(Diagnostic("unknown meeting id"))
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


def sentences(summary):
    parts = re.split(r"(?<=[.!?])\s+|[\r\n]+", summary)
    return [part.strip() for part in parts if part.strip()]


def _evidence_queries(conn, meeting_id, summary):
    if not summary or not conn.execute(
        "SELECT 1 FROM segments WHERE meeting_id = ? LIMIT 1", [meeting_id]
    ).fetchone():
        return []
    return sentences(summary)


def _faithfulness(conn, config, meeting_id, queries):
    if not queries:
        return None
    supported = 0
    with open_store_embedder(conn, role=config.models["embed"]) as embedder:
        for sentence in queries:
            hits = rank_vector(conn, embedder.embed_query(sentence), "segment", 3, meeting_id)
            verdict = role_contracts.judge(
                "supported", sentence, [hit.text for hit in hits], config=config
            )
            supported += verdict["verdict"] == 1
    return supported / len(queries)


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
        queries = _evidence_queries(conn, meeting_id, summary)
        return {
            "coverage": coverage,
            "faithfulness": _faithfulness(conn, config, meeting_id, queries),
        }


def calls(gold, config, stores):
    judge = embed = 0
    for row in gold:
        meeting_id = row["meeting_id"]
        with closing(open_find_store(meeting_store(stores, meeting_id))) as conn:
            summary = _summary(conn, meeting_id)
            if summary is not None:
                queries = _evidence_queries(conn, meeting_id, summary)
                judge += len(row["key_points"]) + len(queries)
                if queries and read_stored_embedder(conn)[1] == "openai":
                    embed += 1 + submitted_queries(config.models["embed"], queries)
                else:
                    embed += len(queries)
    return {"judge": judge, "embed": embed}
