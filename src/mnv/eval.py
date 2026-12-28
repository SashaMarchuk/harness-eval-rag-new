"""Measure retrieval against labeled questions in a local layer store."""

import json
from pathlib import Path
from typing import NamedTuple

from mnv.config import RoleConfig
from mnv.diagnostics import Diagnostic
from mnv.semantic import SemanticHit, open_store_embedder, rank_vector
from mnv.store import STORE_FILE, StoreError, open_store_reader


class EvalError(Exception):
    """A question file error safe to report at the command line."""


class EvalRates(NamedTuple):
    utterance: float
    segment: float
    meeting: float


def _load_questions(path: Path) -> list[tuple[str, str, str]]:
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise EvalError(Diagnostic("cannot read {}: {}", path, exc.strerror)) from exc
    except UnicodeError as exc:
        raise EvalError(Diagnostic("cannot read {}: invalid UTF-8", path)) from exc
    except (ValueError, RecursionError) as exc:
        raise EvalError(Diagnostic("cannot read {}: invalid JSON", path)) from exc

    if not isinstance(rows, list) or not rows:
        raise EvalError(Diagnostic("{}: expected a non-empty array of questions", path))

    questions = []
    for number, row in enumerate(rows, start=1):
        try:
            question, meeting_id, utterance_id = row["question"], row["meeting_id"], row["utterance_id"]
        except (TypeError, KeyError) as exc:
            raise EvalError(
                Diagnostic("{}: entry {} must contain question, meeting_id and utterance_id", path, number)
            ) from exc
        if not all(
            isinstance(value, str) and value.strip() for value in (question, meeting_id, utterance_id)
        ):
            raise EvalError(Diagnostic("{}: entry {} must use non-empty strings", path, number))
        questions.append((question, meeting_id, utterance_id))
    return questions


def _has_hit(hits: list[SemanticHit], expected: str | None) -> bool:
    return any(hit.item_id == expected for hit in hits)


def evaluate(path: Path, store_dir: Path, *, role: RoleConfig | None = None, mode=None) -> EvalRates:
    questions = _load_questions(path)
    database = store_dir / STORE_FILE
    if not database.exists():
        raise StoreError(Diagnostic("eval store missing; run mnv ingest first"))
    with open_store_reader(store_dir, guarded=False, mode=mode) as conn:
        parents = dict(conn.execute("SELECT utterance_id, segment_id FROM utterances").fetchall())

        utterance_hits = segment_hits = meeting_hits = 0
        with open_store_embedder(conn, quiet=True, role=role) as backend:
            for question, meeting_id, utterance_id in questions:
                vector = backend.embed_query(question)
                utterance_hits += _has_hit(rank_vector(conn, vector, "utterance", 5), utterance_id)
                segment_hits += _has_hit(
                    rank_vector(conn, vector, "segment", 3), parents.get(utterance_id)
                )
                meeting_hits += _has_hit(rank_vector(conn, vector, "meeting", 1), meeting_id)

    total = len(questions)
    return EvalRates(utterance_hits / total, segment_hits / total, meeting_hits / total)
