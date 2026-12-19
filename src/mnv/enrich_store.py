"""Read and publish generated notes in a collection store."""

import os
import shutil
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path

import duckdb


@dataclass(frozen=True)
class Segment:
    segment_id: str
    utterances: list[tuple[int, str | None, str]]


@dataclass(frozen=True)
class Meeting:
    meeting_id: str
    date: str | None
    metadata: list[str]
    segments: list[Segment]


def read_meetings(store: Path) -> list[Meeting]:
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        rows = conn.execute(
            "SELECT meeting_id, date, metadata FROM meetings "
            "WHERE duplicate_of IS NULL ORDER BY meeting_id"
        ).fetchall()
        meetings = []
        for meeting_id, date, metadata in rows:
            segments = []
            for (segment_id,) in conn.execute(
                "SELECT segment_id FROM segments WHERE meeting_id = ? ORDER BY position",
                [meeting_id],
            ).fetchall():
                utterances = conn.execute(
                    "SELECT position, speaker, text FROM utterances "
                    "WHERE segment_id = ? AND meeting_id = ? ORDER BY position",
                    [segment_id, meeting_id],
                ).fetchall()
                segments.append(Segment(segment_id, utterances))
            meetings.append(Meeting(meeting_id, date, metadata, segments))
    return meetings


@contextmanager
def staged_store(store: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    tmp = store.with_name(store.name + ".tmp")
    wal = tmp.with_name(tmp.name + ".wal")
    try:
        for leftover in (tmp, wal):
            leftover.unlink(missing_ok=True)
        shutil.copyfile(store, tmp)
        with closing(duckdb.connect(str(tmp))) as conn:
            conn.begin()
            yield conn
            conn.commit()
            conn.execute("CHECKPOINT")
        os.replace(tmp, store)
    finally:
        for leftover in (tmp, wal):
            leftover.unlink(missing_ok=True)


def publish_notes(
    store: Path, meeting: Meeting, segment_notes: list[dict], summary: str,
) -> None:
    with staged_store(store) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS segment_notes (
                segment_id VARCHAR PRIMARY KEY, title VARCHAR NOT NULL, summary VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS meeting_notes (
                meeting_id VARCHAR PRIMARY KEY, summary VARCHAR NOT NULL
            );
        """)
        for segment, note in zip(meeting.segments, segment_notes, strict=True):
            conn.execute(
                "INSERT OR REPLACE INTO segment_notes VALUES (?, ?, ?)",
                [segment.segment_id, note["title"], note["summary"]],
            )
        conn.execute(
            "INSERT OR REPLACE INTO meeting_notes VALUES (?, ?)",
            [meeting.meeting_id, summary],
        )
