"""Route each manifest file to a collection, an exclusion or a hold (COL-001, COL-003).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md

The order is fixed: a person decision first, then the first rule whose conditions all
match (D-05). `keywords` rules and the classify pre-score read the first 5,000 characters
of the reader text (D-08). With the classify role on, a file no rule decides is scored
against each described collection (COL-002, D-09); otherwise it is held with the reason
`no rule matched`. Only such undecided files are ever sent to classify (COL-003).
Routing reads the manifest only; `save_decisions` writes the result and the new scores
in one transaction.
"""

import hashlib
import json
import os
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import PurePosixPath

from mnv.config import Config, ConfigError, RoutingRule, credential_values, redact_diagnostic
from mnv.diagnostics import Diagnostic
from mnv.ingest import Transcript, parse_transcript_bytes, read_bytes, transcript_text
from mnv.manifest import name_suffix, now_utc
from mnv.path_checks import cache_path, check_name
from mnv.providers import ProviderError
from mnv.role_contracts import classify
from mnv.sources import format_line, parse_error_reason

# COL-001 and COL-002: keywords and the pre-score read this many characters of the text.
TEXT_CHARS = 5000
# COL-002: the literal question, asked once per collection with a description.
CLASSIFY_QUESTION = "Does this meeting belong here: {description}?"
CLASSIFY_MARGIN = 0.2
# Pitfall 13: 0.85 - 0.65 == 0.19999999999999996, so score comparisons allow this tolerance.
_TOLERANCE = 1e-9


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
    is_doc_export: bool = False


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
    # The person decision of an unreadable file: it needs no content, so it still decides
    # which stores may keep the file's rows (COL-003, COL-006).
    unreadable_decisions: dict[str, Decision] = field(default_factory=dict)
    # Scores asked in this run, as (sha256, question, score); `save_decisions` stores them.
    new_scores: list[tuple[str, str, float]] = field(default_factory=list)


@dataclass
class _PreScore:
    """What the COL-002 pre-score needs for one routing run."""

    config: Config
    # (collection name, question) for each described collection, in name order.
    questions: list[tuple[str, str]]
    cache: dict[tuple[str, str], float]
    secrets: set[str]

    def decide(self, file: ManifestFile, run: RoutingRun) -> Decision:
        scores = {}
        for name, question in self.questions:
            key = (file.sha256, question)
            score = self.cache.get(key)
            if score is None:
                try:
                    score = classify(question, file.text, config=self.config)
                except ProviderError as exc:
                    # D-09, Pitfall 8: later lines can echo the prompt (meeting text).
                    detail = exc.args[0]
                    if isinstance(detail, Diagnostic):
                        first = detail.first_line()
                    else:
                        first = (str(exc).splitlines() or [Diagnostic("error")])[0]
                    reason = "classify failed: " + redact_diagnostic(first, self.secrets)
                    run.errors.append(Diagnostic("{}: classify failed: {}", file.meeting_id, first))
                    return Decision("hold", None, "error", reason)
                self.cache[key] = score
                run.new_scores.append((file.sha256, question, score))
            scores[name] = score
        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        best_name, best = ranked[0]
        # Resolution 4: with one described collection the next score is 0.0.
        runner_up = ranked[1][1] if len(ranked) > 1 else 0.0
        if (
            best >= self.config.routing.classify_threshold - _TOLERANCE
            and best - runner_up >= CLASSIFY_MARGIN - _TOLERANCE
        ):
            return Decision("collection", best_name, "score", "classify", scores=scores)
        return Decision("hold", None, "score", "classify not confident", scores=scores)


def _pre_score(conn: sqlite3.Connection, config: Config) -> _PreScore | None:
    """The pre-score of this run, or None when classify is off or no collection is described."""
    provider = config.models["classify"].provider
    if provider is None:
        raise ConfigError(Diagnostic("missing required key models.classify.type"))
    questions = [
        (name, CLASSIFY_QUESTION.format(description=collection.description))
        for name, collection in sorted(config.collections.items())
        if collection.description is not None
    ]
    if provider == "off" or not questions:
        return None
    cache = {
        (sha256, question): score
        for sha256, question, score in conn.execute(
            "SELECT sha256, question, score FROM classify_scores"
        )
    }
    secrets = credential_values(config.diagnostic_credential_names, os.environ)
    return _PreScore(config, questions, cache, secrets)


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
    check_name(row["meeting_id"])
    path = cache_path(config.data_dir, row["source"], row["cache_path"])
    raw = read_bytes(path, config.limits)
    name = row["name"]
    doc_export = row["is_doc_export"]
    if doc_export is None:
        # Older manifests only distinguish exports by a cache suffix mismatch.
        doc_export = name_suffix(name) != PurePosixPath(row["cache_path"]).suffix
    created = row["created_time"]
    filename = None if doc_export else name
    transcript = parse_transcript_bytes(
        raw,
        limits=config.limits,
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
        text=transcript_text(raw, filename=filename, format=row["format"], limits=config.limits)[:TEXT_CHARS],
        is_doc_export=bool(row["is_doc_export"]),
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


def _person_decision(person: sqlite3.Row | None, config: Config) -> Decision | None:
    if person is None:
        return None
    name = person["collection"]
    if name is None:
        return Decision("exclude", None, "person", "person")
    if name in config.collections:
        return Decision("collection", name, "person", "person")
    return Decision("hold", None, "person", f"person decision names unknown collection {name}")


def _decide(file: ManifestFile, person: sqlite3.Row | None, config: Config) -> Decision:
    decision = _person_decision(person, config)
    if decision is not None:
        return decision
    for rule in config.routing.rules:
        if _matches(rule, file):
            # A matching hold rule decides too: it does not fall through.
            return Decision(rule.action, rule.collection, "rule", f"rule {rule.number}", rule=rule.number)
    return Decision("hold", None, "none", "no rule matched")


def route_manifest(conn: sqlite3.Connection, config: Config) -> RoutingRun:
    """Route every current manifest file; reads the manifest and the cache, writes nothing."""
    pre_score = _pre_score(conn, config)
    people = {
        row["meeting_id"]: row for row in conn.execute("SELECT * FROM person_decisions")
    }
    rows = conn.execute(
        "SELECT files.*, is_doc_export FROM files"
        " LEFT JOIN drive_file_provenance USING (source, source_file_id)"
        # A refused replacement retains the last successful cache, just like a read error.
        " WHERE status != 'removed' AND cache_path IS NOT NULL"
        " ORDER BY meeting_id"
    ).fetchall()
    run = RoutingRun()
    for row in rows:
        meeting_id = row["meeting_id"]
        try:
            file = _read_file(row, config)
        except (OSError, ValueError) as exc:
            run.unreadable.add(meeting_id)
            if isinstance(exc, OSError):
                reason = exc.strerror or Diagnostic("cannot read")
            else:
                reason = parse_error_reason(exc)
            run.errors.append(Diagnostic("cannot read {}: {}", meeting_id, reason))
            person = _person_decision(people.get(meeting_id), config)
            if person is not None:
                run.unreadable_decisions[meeting_id] = person
            continue
        run.files[meeting_id] = file
        decision = _decide(file, people.get(meeting_id), config)
        if decision.basis == "none" and pre_score is not None:
            # Only a file no person and no rule decided reaches classify (COL-003).
            decision = pre_score.decide(file, run)
        run.decisions[meeting_id] = decision
    return run


def save_decisions(conn: sqlite3.Connection, run: RoutingRun) -> None:
    """Store every decision in `routing` and the new classify scores, and drop rows of files
    no longer in the manifest."""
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
        # A person decision needs no content, so an unreadable file still gets it as its
        # row (COL-001, COL-003); the date stays as stored, since the file cannot be parsed.
        for meeting_id, decision in run.unreadable_decisions.items():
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
                    None if previous is None else previous[0],
                    routed_at,
                ),
            )
        conn.executemany(
            "INSERT OR IGNORE INTO classify_scores (sha256, question, score) VALUES (?, ?, ?)",
            run.new_scores,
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


def all_decisions(run: RoutingRun) -> dict[str, Decision]:
    """Every decision of the run: the routed files and the person decisions of unreadable ones."""
    return {**run.unreadable_decisions, **run.decisions}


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
