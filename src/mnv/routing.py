"""Route each manifest file to a collection, an exclusion or a hold (COL-001, COL-003).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md

The order is fixed: a person decision first, then the first rule whose conditions all
match (D-05). `keywords` rules and the classify pre-score read the first 5,000 characters
of the reader text (D-08). A file that nothing decides is held with the reason
`no rule matched`.
Routing reads the manifest only; `save_decisions` writes the result in one transaction.
"""

import hashlib
import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import PurePosixPath

from mnv.config import Config, RoutingRule
from mnv.ingest import Transcript, parse_transcript_bytes, transcript_text
from mnv.manifest import name_suffix, now_utc
from mnv.sources import format_line, parse_error_reason

# COL-001 and COL-002: keywords and the pre-score read this many characters of the text.
TEXT_CHARS = 5000


@dataclass(frozen=True)
class ManifestFile:
    """One routable manifest row with its cache bytes, parsed once per run."""

    meeting_id: str
    source: str
    source_file_id: str
    name: str
    path: str | None
    origin: str
    format: str | None
    sha256: str
    first_sync: str
    raw: bytes
    transcript: Transcript
    # The first TEXT_CHARS characters of `transcript_text` (D-08).
    text: str


@dataclass(frozen=True)
class Decision:
    action: str
    collection: str | None
    basis: str
    reason: str
    rule: int | None = None
    scores: dict[str, float] | None = None


@dataclass
class RoutingRun:
    files: dict[str, ManifestFile] = field(default_factory=dict)
    decisions: dict[str, Decision] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    unreadable: set[str] = field(default_factory=set)


def _rule_path(row: sqlite3.Row, config: Config) -> str | None:
    """The path a `folder` condition reads (D-07); None never matches."""
    if row["origin"] != "sync":
        return None
    source = config.sources.get(row["source"])
    if source is None:
        return None
    if source.type == "folder":
        return row["source_file_id"]
    if source.type == "gdrive":
        return row["source_path"]
    return None


def _read_file(row: sqlite3.Row, config: Config) -> ManifestFile:
    raw = (config.data_dir / row["cache_path"]).read_bytes()
    name = row["name"]
    # A Google Doc export is cached as `.txt` and parsed without its title as a file
    # name, as sync does, so a title such as `x.docx` never selects the DOCX reader.
    doc_export = name_suffix(name) != PurePosixPath(row["cache_path"]).suffix
    created = row["created_time"]
    filename = None if doc_export else name
    transcript = parse_transcript_bytes(
        raw,
        filename=filename,
        format=row["format"],
        meeting_id=row["meeting_id"],
        drive_created_time=datetime.fromisoformat(created) if created else None,
    )
    return ManifestFile(
        meeting_id=row["meeting_id"],
        source=row["source"],
        source_file_id=row["source_file_id"],
        name=name,
        path=_rule_path(row, config),
        origin=row["origin"],
        format=row["format"],
        sha256=hashlib.sha256(raw).hexdigest(),
        first_sync=row["first_sync"],
        raw=raw,
        transcript=transcript,
        text=transcript_text(raw, filename=filename, format=row["format"])[:TEXT_CHARS],
    )


def _matches(rule: RoutingRule, file: ManifestFile) -> bool:
    if rule.source is not None and file.source != rule.source:
        return False
    if rule.folder is not None and (file.path is None or not file.path.startswith(rule.folder)):
        return False
    if rule.name is not None and rule.name.search(file.name) is None:
        return False
    if rule.participants is not None and not any(
        utterance.speaker is not None and rule.participants.search(utterance.speaker)
        for utterance in file.transcript.utterances
    ):
        return False
    return rule.keywords is None or rule.keywords.search(file.text) is not None


def _decide(file: ManifestFile, person: sqlite3.Row | None, config: Config) -> Decision:
    if person is not None:
        name = person["collection"]
        if name is None:
            return Decision("exclude", None, "person", "person")
        if name in config.collections:
            return Decision("collection", name, "person", "person")
        return Decision("hold", None, "person", f"person decision names unknown collection {name}")
    for rule in config.routing.rules:
        if _matches(rule, file):
            # A matching hold rule decides too: it does not fall through.
            return Decision(rule.action, rule.collection, "rule", f"rule {rule.number}", rule=rule.number)
    return Decision("hold", None, "none", "no rule matched")


def route_manifest(conn: sqlite3.Connection, config: Config) -> RoutingRun:
    """Route every current manifest file; reads the manifest and the cache, writes nothing."""
    people = {
        row["meeting_id"]: row for row in conn.execute("SELECT * FROM person_decisions")
    }
    rows = conn.execute(
        "SELECT * FROM files WHERE status != 'removed' AND cache_path IS NOT NULL"
        " ORDER BY meeting_id"
    ).fetchall()
    run = RoutingRun()
    for row in rows:
        meeting_id = row["meeting_id"]
        try:
            file = _read_file(row, config)
        except OSError as exc:
            run.unreadable.add(meeting_id)
            run.errors.append(f"cannot read {meeting_id}: {exc.strerror or 'cannot read'}")
            continue
        except ValueError as exc:
            run.unreadable.add(meeting_id)
            run.errors.append(f"cannot read {meeting_id}: {parse_error_reason(exc)}")
            continue
        run.files[meeting_id] = file
        run.decisions[meeting_id] = _decide(file, people.get(meeting_id), config)
    return run


def save_decisions(conn: sqlite3.Connection, run: RoutingRun) -> None:
    """Store every decision in `routing`, and drop rows of files no longer in the manifest."""
    routed_at = now_utc()
    conn.execute("BEGIN IMMEDIATE")
    try:
        for meeting_id, decision in run.decisions.items():
            day = run.files[meeting_id].transcript.date
            conn.execute(
                "INSERT OR REPLACE INTO routing (meeting_id, decision, collection, basis, rule,"
                " reason, scores, date, routed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    meeting_id,
                    decision.action,
                    decision.collection,
                    decision.basis,
                    decision.rule,
                    decision.reason,
                    None if decision.scores is None else json.dumps(decision.scores, sort_keys=True),
                    None if day is None else day.isoformat(),
                    routed_at,
                ),
            )
        # An unreadable file keeps its previous row; a removed file loses its row.
        kept = set(run.decisions) | run.unreadable
        for (meeting_id,) in conn.execute("SELECT meeting_id FROM routing").fetchall():
            if meeting_id not in kept:
                conn.execute("DELETE FROM routing WHERE meeting_id = ?", (meeting_id,))
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


def decision_line(meeting_id: str, decision: Decision) -> str:
    """One tab-separated line: meeting id, collection or excluded or held, reason, scores."""
    if decision.action == "collection":
        label = decision.collection or ""
    else:
        label = "excluded" if decision.action == "exclude" else "held"
    scores = None
    if decision.scores is not None:
        scores = " ".join(f"{name}={score:.2f}" for name, score in sorted(decision.scores.items()))
    return format_line(meeting_id, label, decision.reason, scores)
