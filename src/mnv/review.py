"""`mnv review`: list held files and record a person's decision (COL-003, D-01, D-03, D-12).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md

A person decision is keyed by the meeting id, which never changes for a file (SRC-004), so
it survives renames and content changes and wins over rules and scores on every later
build. Review-band duplicate pairs (COL-004, D-12) follow the held files; no command
resolves a pair in this phase.
"""

import json
import sqlite3

from mnv.config import Config
from mnv.diagnostics import Diagnostic
from mnv.manifest import now_utc
from mnv.routing import Decision, decision_line
from mnv.search import strip_control_chars
from mnv.sources import format_line


class ReviewError(Exception):
    """A one-line command error; the command prints it and exits 1."""


def _field(value: str) -> str:
    # As `mnv.sources.format_line`: a name holding a tab, a newline or a Unicode line
    # separator must not split or forge an output line.
    return strip_control_chars(value).replace(" ", " ").replace(" ", " ")


def _scores(raw: str | None) -> str:
    if raw is None:
        return "-"
    scores = json.loads(raw)
    return " ".join(f"{name}={score:.2f}" for name, score in sorted(scores.items()))


def review_lines(conn: sqlite3.Connection) -> list[str]:
    """One line per held file, then one line per review-band duplicate pair."""
    rows = conn.execute(
        "SELECT routing.meeting_id, files.source, files.name, routing.date, routing.reason,"
        " routing.scores FROM routing JOIN files ON files.meeting_id = routing.meeting_id"
        " WHERE routing.decision = 'hold' ORDER BY routing.meeting_id"
    ).fetchall()
    held = [
        "\t".join(
            _field(value)
            for value in (
                row["meeting_id"],
                row["source"],
                row["name"],
                row["date"] or "no date",
                row["reason"],
                _scores(row["scores"]),
            )
        )
        for row in rows
    ]
    pairs = conn.execute(
        "SELECT collection, meeting_a, meeting_b, similarity FROM duplicate_pairs"
        " ORDER BY collection, meeting_a, meeting_b"
    ).fetchall()
    return held + [
        format_line(
            row["meeting_a"],
            row["collection"],
            f"possible duplicate of {row['meeting_b']}",
            f"similarity {row['similarity']:.2f}",
        )
        for row in pairs
    ]


def check_collection(config: Config, collection: str | None) -> None:
    """D-03: NAME must be a configured collection; None (exclude) always passes."""
    if collection is not None and collection not in config.collections:
        raise ReviewError(Diagnostic("unknown collection {}", collection))


def record_decision(
    conn: sqlite3.Connection, config: Config, meeting_id: str, collection: str | None
) -> str:
    """Store a person's decision (None means exclude) and return its route line."""
    check_collection(config, collection)
    row = conn.execute("SELECT status FROM files WHERE meeting_id = ?", (meeting_id,)).fetchone()
    if row is None:
        raise ReviewError(Diagnostic("unknown meeting id {}", meeting_id))
    if row["status"] == "removed":
        raise ReviewError(Diagnostic("meeting {} is removed", meeting_id))
    if collection is None:
        decision = Decision("exclude", None, "person", "person")
    else:
        decision = Decision("collection", collection, "person", "person")
    now = now_utc()
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute(
            "INSERT OR REPLACE INTO person_decisions (meeting_id, collection, decided_at)"
            " VALUES (?, ?, ?)",
            (meeting_id, collection, now),
        )
        # The routing row changes at once, so the file leaves the held list now; the
        # stores change on the next build.
        previous = conn.execute(
            "SELECT date FROM routing WHERE meeting_id = ?", (meeting_id,)
        ).fetchone()
        conn.execute(
            "INSERT OR REPLACE INTO routing (meeting_id, decision, collection, basis, rule,"
            " reason, scores, date, routed_at) VALUES (?, ?, ?, ?, NULL, ?, NULL, ?, ?)",
            (
                meeting_id,
                decision.action,
                decision.collection,
                decision.basis,
                decision.reason,
                None if previous is None else previous["date"],
                now,
            ),
        )
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    return decision_line(meeting_id, decision)
