"""Show one meeting with its utterance positions (SEM-005).

Requirement text:
openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.

The printed positions are the stored 1-based `utterances.position` values (LAY-001), the numbers
EVAL-003 gold files cite. Stores are opened read-only on a guarded connection, and no embedder is
loaded (D-08).
"""

from collections.abc import Iterable
from contextlib import ExitStack, closing
from dataclasses import dataclass

from mnv.diagnostics import Diagnostic
from mnv.find import StoreRef, open_find_store
from mnv.store import StoreError


@dataclass(frozen=True)
class ShownMeeting:
    title: str
    date: str | None
    # Each utterance is (position, start seconds, speaker, text, original), ordered by position.
    utterances: tuple[tuple[int, int | None, str | None, str, str | None], ...]


def show_meeting(stores: Iterable[StoreRef], meeting_id: str) -> ShownMeeting:
    """The meeting from the first store that holds it, with utterances in position order.

    Meeting ids are unique across the service (D-13), so at most one store matches. Every
    store is opened and checked first, so a missing or old store is an error even when an
    earlier store holds the meeting (ticket 100, option A).
    """
    with ExitStack() as opened:
        conns = [opened.enter_context(closing(open_find_store(ref))) for ref in stores]
        for conn in conns:
            meeting = conn.execute(
                "SELECT title, date FROM meetings WHERE meeting_id = ?", [meeting_id]
            ).fetchone()
            if meeting is None:
                continue
            columns = {row[0] for row in conn.execute("DESCRIBE utterances").fetchall()}
            original = "text_original" if "text_original" in columns else "NULL"
            rows = conn.execute(
                f"SELECT position, start_seconds, speaker, text, {original} FROM utterances "
                "WHERE meeting_id = ? ORDER BY position",
                [meeting_id],
            ).fetchall()
            title, date = meeting
            return ShownMeeting(title, date, tuple(tuple(row) for row in rows))
    raise StoreError(Diagnostic("unknown meeting id {}", meeting_id))
