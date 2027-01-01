"""Read and publish generated notes in a collection store."""

import json
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

from mnv.build import staged_store
from mnv.config import RoleConfig
from mnv.diagnostics import Diagnostic
from mnv.enrich_items import Item
from mnv.layers import _unit_mean
from mnv.store import (
    Backend,
    Embedder,
    StoreError,
    check_mode,
    check_store_identity,
    rebuild_command,
)
from mnv.terms import term_rows
from mnv.windows import window_header


@dataclass(frozen=True)
class Segment:
    segment_id: str
    # Owned, complete utterances for meeting-wide citation and language checks.
    utterances: list[tuple[int, str | None, str]]
    prompt_lines: list[tuple[int, str | None, str]]
    originals: dict[int, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Meeting:
    meeting_id: str
    title: str
    date: str | None
    metadata: list[str]
    segments: list[Segment]
    published: str | None = None


def _read_segments(conn: duckdb.DuckDBPyConnection, meeting_id: str, *, english=False) -> list[Segment]:
    owned = defaultdict(list)
    members = defaultdict(list)
    sources = {}
    originals = defaultdict(dict)
    original = "text_original" if english else "NULL"
    rows = conn.execute(
        f"SELECT position, speaker, text, segment_id, window_ids, {original}, start_seconds FROM utterances "
        "WHERE meeting_id = ? ORDER BY position", [meeting_id],
    ).fetchall()
    for position, speaker, text, owner, _, source, _ in rows:
        owned[owner].append((position, speaker, text))
        if source is not None:
            originals[owner][position] = source
        sources[position] = (speaker, " ".join(text.split()))

    # Match build_meeting_layers' record order when interpreting window text.
    # A stable sort preserves source position for equal timestamps.
    if all(row[-1] is not None for row in rows):
        rows.sort(key=lambda row: row[-1])
    for position, _, _, _, window_ids, _, _ in rows:
        for window_id in window_ids:
            members[window_id].append(position)

    # Windows render a speaker prefix for every included utterance or fragment.
    # Walk their known members in order, so colons in speech never act as delimiters.
    offsets = defaultdict(int)
    spans = {}
    for window_id, segment_id, text in conn.execute(
        "SELECT window_id, segment_id, text FROM windows WHERE meeting_id = ? ORDER BY position",
        [meeting_id],
    ).fetchall():
        bounds = spans.setdefault(segment_id, {})
        remaining = len(" ".join(text.split()))
        for position in members[window_id]:
            speaker, source = sources[position]
            if speaker is not None:
                remaining -= len(" ".join(f"{speaker}:".split())) + 1
            start = offsets[position]
            if start == len(source):
                start = 0  # A whole turn repeated by window overlap.
            elif source[start:start + 1] == " ":
                start += 1
            end = min(len(source), start + remaining)
            offsets[position] = end
            first = bounds[position][0] if position in bounds else start
            bounds[position] = (first, end)
            remaining -= end - start + 1  # Space before the next member.

    segments = []
    for segment_id, bounds in spans.items():
        lines = [(pos, sources[pos][0], sources[pos][1][start:end])
                 for pos, (start, end) in sorted(bounds.items())]
        segments.append(Segment(segment_id, owned[segment_id], lines, originals[segment_id]))
    return segments


def read_meetings(
    store: Path, meeting: str | None = None, *, include_duplicates: bool = False, mode=None, rebuild=None,
) -> list[Meeting]:
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        english = check_mode(conn, mode, rebuild or rebuild_command(store.parent)) == "english"
        tables = {row[0] for row in conn.execute("SHOW TABLES").fetchall()}
        published = dict(conn.execute("SELECT meeting_id, cache_digest FROM enrichment_state").fetchall()) \
            if "enrichment_state" in tables else {}
        rows = conn.execute(
            "SELECT meeting_id, title, date, metadata FROM meetings "
            "WHERE (? OR duplicate_of IS NULL) AND (? IS NULL OR meeting_id = ?) ORDER BY meeting_id",
            [include_duplicates, meeting, meeting],
        ).fetchall()
        meetings = []
        for meeting_id, title, date, metadata in rows:
            segments = _read_segments(conn, meeting_id, english=english)
            meetings.append(Meeting(meeting_id, title, date, metadata, segments, published.get(meeting_id)))
    return meetings


def store_width(
    store: Path, backend: Backend, remote_role: RoleConfig | None, rebuild: str | None = None,
) -> int | None:
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        metadata = dict(conn.execute("SELECT key, value FROM store_info").fetchall())
    return check_store_identity(metadata, str(store), backend, remote_role, command="mnv build", rebuild=rebuild)


def refresh_windows(
    conn: duckdb.DuckDBPyConnection, meeting: Meeting, segment: Segment,
    title: str, embedder: Embedder,
) -> None:
    windows = conn.execute(
        "SELECT window_id, speakers, text FROM windows "
        "WHERE meeting_id = ? AND segment_id = ? ORDER BY position",
        [meeting.meeting_id, segment.segment_id],
    ).fetchall()
    headers = [window_header(meeting.title, meeting.date, speakers, segment_title=title)
               for _, speakers, _ in windows]
    documents = [f"{header}\n{text}" for header, (_, _, text) in zip(headers, windows, strict=True)]
    try:
        vectors = embedder.embed(documents)
    except (ValueError, RuntimeError) as exc:
        raise StoreError(Diagnostic("cannot embed enriched windows")) from exc
    if vectors.shape != (len(windows), embedder.dimension):
        raise StoreError(Diagnostic("invalid enriched window embedding dimensions"))
    for (window_id, _, _), header, document, vector in zip(
        windows, headers, documents, vectors, strict=True,
    ):
        conn.execute("UPDATE windows SET header = ?, embedding = ? WHERE window_id = ?",
                     [header, vector.tolist(), window_id])
        terms, length = term_rows("window", window_id, document)
        conn.execute("DELETE FROM terms WHERE item_type = 'window' AND item_id = ?", [window_id])
        if terms:
            conn.executemany("INSERT INTO terms VALUES (?, ?, ?, ?)", terms)
        conn.execute("UPDATE term_docs SET length = ? WHERE item_type = 'window' AND item_id = ?",
                     [length, window_id])
    conn.execute("UPDATE segments SET embedding = ? WHERE segment_id = ?",
                 [_unit_mean(vectors).tolist(), segment.segment_id])


def publish_notes(
    store: Path, meeting: Meeting, segment_notes: list[dict], summary: str, embedder: Embedder,
    items: list[Item], cache_digest: str,
) -> None:
    with staged_store(store) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS segment_notes (
                segment_id VARCHAR PRIMARY KEY, title VARCHAR NOT NULL, summary VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS meeting_notes (
                meeting_id VARCHAR PRIMARY KEY, summary VARCHAR NOT NULL
            );
            CREATE TABLE IF NOT EXISTS enrichment_state (
                meeting_id VARCHAR PRIMARY KEY, cache_digest VARCHAR NOT NULL
            );
        """)
        for segment, note in zip(meeting.segments, segment_notes, strict=True):
            conn.execute(
                "INSERT OR REPLACE INTO segment_notes VALUES (?, ?, ?)",
                [segment.segment_id, note["title"], note["summary"]],
            )
            refresh_windows(conn, meeting, segment, note["title"], embedder)
        conn.execute(
            "INSERT OR REPLACE INTO meeting_notes VALUES (?, ?)",
            [meeting.meeting_id, summary],
        )
        publish_items(conn, meeting.meeting_id, items, embedder)
        conn.execute("INSERT OR REPLACE INTO enrichment_state VALUES (?, ?)",
                     [meeting.meeting_id, cache_digest])


def create_items(conn: duckdb.DuckDBPyConnection, dimension: int) -> None:
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS items (
            item_id VARCHAR PRIMARY KEY, meeting_id VARCHAR NOT NULL,
            segment_id VARCHAR NOT NULL, type VARCHAR NOT NULL,
            first_utterance INTEGER NOT NULL, last_utterance INTEGER NOT NULL,
            speaker VARCHAR, fields JSON NOT NULL, text VARCHAR NOT NULL,
            embedding FLOAT[{dimension}] NOT NULL
        )
    """)


def publish_items(
    conn: duckdb.DuckDBPyConnection, meeting_id: str, items: list[Item], embedder: Embedder,
) -> None:
    create_items(conn, embedder.dimension)
    conn.execute("DELETE FROM items WHERE meeting_id = ?", [meeting_id])
    unique = list({item.item_id: item for item in items}.values())
    insert_items(conn, [
        (item.item_id, meeting_id, item.segment_id, item.type, item.first, item.last,
         item.speaker, json.dumps(item.fields, ensure_ascii=False), item.text)
        for item in unique
    ], embedder)


def insert_items(conn: duckdb.DuckDBPyConnection, rows: list[tuple], embedder: Embedder) -> None:
    """Embed the text, the last value of each row, and store both."""
    if not rows:
        return
    try:
        vectors = embedder.embed([row[-1] for row in rows])
    except (ValueError, RuntimeError) as exc:
        raise StoreError(Diagnostic("cannot embed enriched items")) from exc
    if vectors.shape != (len(rows), embedder.dimension):
        raise StoreError(Diagnostic("invalid enriched item embedding dimensions"))
    conn.executemany("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (*row, vector.tolist()) for row, vector in zip(rows, vectors, strict=True)
    ])
