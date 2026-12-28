"""HTTP API over the saved index: search (API-001) and one meeting (API-002).

The requirement text lives in openspec/specs/api/spec.md.
create_app also adds the page routes from mnv.web to the same app.
"""

import json
import re
from collections import Counter
from contextlib import ExitStack, closing
from math import isfinite
from pathlib import Path
from urllib.parse import quote

import duckdb
from fastapi import FastAPI, HTTPException, Response

from mnv.config import Config, ConfigError
from mnv.find import Filters, open_find_store, resolve_stores
from mnv.find import search as search_stores
from mnv.index import DEFAULT_INDEX_DIR, FORMAT_VERSION, INDEX_FILE, K1, TOKENIZER, B
from mnv.path_checks import check_name
from mnv.search import (
    Hit,
    SearchError,
    display_speaker,
    format_time,
    load_index,
    make_snippet,
    search,
)
from mnv.store import StoreError, check_mode, store_file
from mnv.translation import Question

MEETING_NOT_FOUND = "meeting not found"

INDEX_UNAVAILABLE = "the search index is missing or unreadable; build it with: mnv index <folder>"
DEFAULT_K = 5
MAX_K = 20
BAD_QUERY = "q is required and must not be empty"
BAD_K = f"k must be a whole number from 1 to {MAX_K}"
# Only ASCII digits (\d also matches non-ASCII digits), at most 9, so int() never gets a huge string.
_K_RE = re.compile(r"[0-9]{1,9}")
# JSON escapes can decode to lone surrogates that cannot be rendered as UTF-8.
_SURROGATE_RE = re.compile(r"[\ud800-\udfff]")
# /api/search and the search page catch exactly this set of index errors.
_INDEX_ERRORS = (
    SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError,
    ConfigError, StoreError, duckdb.Error,
)


def parse_k(raw: str | None) -> int:
    """Return the number of results to serve; anything but a whole number 1..MAX_K is a 400."""
    if raw is None:
        return DEFAULT_K
    if _K_RE.fullmatch(raw) is None or not 1 <= int(raw) <= MAX_K:
        raise HTTPException(status_code=400, detail=BAD_K)
    return int(raw)


def result_fields(hit: Hit, title: str | None) -> dict:
    """One search result with the six API-001 fields; a missing title is the meeting id.

    A missing speaker is shown as Unknown; a missing start stays null, never 0 (ING-002).
    """
    return {
        "meeting_id": hit.meeting_id,
        "title": title or hit.meeting_id,
        "speaker": display_speaker(hit.speaker),
        "start_seconds": hit.start_seconds,
        "time": format_time(hit.start_seconds),
        "snippet": hit.snippet,
    }


def _nonnegative_int(value: object) -> bool:
    return type(value) is int and value >= 0


def _valid_time(value: object) -> bool:
    return _nonnegative_int(value) or (type(value) is float and isfinite(value) and value >= 0)


def _valid_text(value: object) -> bool:
    return isinstance(value, str) and _SURROGATE_RE.search(value) is None


def _index_titles(index: dict) -> dict[str, str | None]:
    """Check the saved index before ranking and return the titles by meeting ID."""
    if not isinstance(index, dict) or type(index.get("version")) is not int:
        raise SearchError("invalid index version")
    if index["version"] != FORMAT_VERSION:
        raise SearchError("old index format")
    if index["params"] != {"k1": K1, "b": B, "tokenizer": TOKENIZER}:
        raise SearchError("invalid search parameters in index")

    meetings = index["meetings"]
    chunks = index["chunks"]
    postings = index["postings"]
    if not isinstance(meetings, list) or not isinstance(chunks, list) or not chunks:
        raise SearchError("invalid meetings or chunks in index")
    if not isinstance(postings, dict):
        raise SearchError("invalid postings in index")
    for key, size in (("num_meetings", len(meetings)), ("num_chunks", len(chunks))):
        if not _nonnegative_int(index[key]) or index[key] != size:
            raise SearchError("invalid row counts in index")

    titles = {}
    meeting_sizes = {}
    for meeting in meetings:
        meeting_id = meeting["meeting_id"]
        title = meeting["title"]
        if (
            not _valid_text(meeting_id)
            or not meeting_id
            or meeting_id in titles
            or (title is not None and not _valid_text(title))
            or not _nonnegative_int(meeting["chunks"])
        ):
            raise SearchError("invalid meeting in index")
        titles[meeting_id] = title
        meeting_sizes[meeting_id] = meeting["chunks"]

    chunk_lengths = []
    chunk_counts: Counter[str] = Counter()
    for chunk in chunks:
        meeting_id = chunk["meeting_id"]
        speakers = chunk["speakers"]
        length = chunk["length"]
        if (
            not isinstance(meeting_id, str)
            or meeting_id not in titles
            or not (chunk["start_seconds"] is None or _valid_time(chunk["start_seconds"]))
            or not _valid_text(chunk["text"])
            or not isinstance(speakers, list)
            or not speakers
            or not all(speaker is None or _valid_text(speaker) for speaker in speakers)
            or not _nonnegative_int(length)
        ):
            raise SearchError("invalid chunk in index")
        chunk_counts[meeting_id] += 1
        chunk_lengths.append(length)
    if any(chunk_counts[meeting_id] != size for meeting_id, size in meeting_sizes.items()):
        raise SearchError("invalid meeting chunk counts in index")
    if not _nonnegative_int(index["total_length"]) or index["total_length"] != sum(chunk_lengths):
        raise SearchError("invalid total token count in index")

    posted_lengths = [0] * len(chunks)
    for term, posting in postings.items():
        if not term or not _valid_text(term) or not isinstance(posting, list) or not posting:
            raise SearchError("invalid posting in index")
        previous = -1
        for chunk_index, frequency in posting:
            if (
                not _nonnegative_int(chunk_index)
                or not previous < chunk_index < len(chunks)
                or not _nonnegative_int(frequency)
                or not 0 < frequency <= chunk_lengths[chunk_index]
            ):
                raise SearchError("invalid posting entry in index")
            posted_lengths[chunk_index] += frequency
            previous = chunk_index
    if posted_lengths != chunk_lengths:
        raise SearchError("invalid posting frequencies in index")
    return titles


def _store_refs(index_dir: Path, config: Config):
    if config.collections:
        return resolve_stores(config, index_dir=index_dir)
    return resolve_stores(config, store=index_dir)


def _search_results(
    index_dir: Path, q: str, limit: int, config: Config | None = None
) -> tuple[list[dict], Question | None]:
    """Use utterances for store searches so each link points to the matching source row."""
    if config is not None:
        hits, question = search_stores(
            _store_refs(index_dir, config), q, Filters(types=("utterance",)), limit,
            role=config.models["embed"], config=config,
        )
        results = [
            {
                "meeting_id": hit.meeting_id,
                "collection": hit.collection if len(config.collections) > 1 else None,
                "title": hit.title or hit.meeting_id,
                "speaker": display_speaker(hit.speakers[0]),
                "start_seconds": hit.start_seconds,
                "time": format_time(hit.start_seconds),
                "snippet": make_snippet(hit.text),
                "text": hit.text,
                "text_original": hit.text_original,
                "language": hit.language,
                **question.payload(),
            }
            for hit in hits
        ]
        return results, question
    index = load_index(index_dir)
    titles = _index_titles(index)
    hits = search(index, q, limit)
    return [result_fields(hit, titles[hit.meeting_id]) for hit in hits], None


def _format_utterance(row: dict) -> dict:
    """One API-002 utterance; a null speaker is Unknown and a null start stays null (ING-002)."""
    speaker, start, text = row["speaker"], row["start_seconds"], row["text"]
    if (
        not (speaker is None or isinstance(speaker, str))
        or not (start is None or _nonnegative_int(start))
        or not isinstance(text, str)
    ):
        raise SearchError("invalid utterance fields")
    return {
        "speaker": display_speaker(speaker),
        "start_seconds": start,
        "time": format_time(start),
        "text": text,
    }


def _store_meeting(index_dir: Path, config: Config, meeting_id: str, collection: str | None) -> dict:
    """Read the same source rows as the store search, without loading a model."""
    with ExitStack() as stack:
        stores = [
            stack.enter_context(closing(open_find_store(ref)))
            for ref in _store_refs(index_dir, config)
            if collection is None or ref.collection == collection
        ]
        for conn in stores:
            row = conn.execute(
                "SELECT title FROM meetings WHERE meeting_id = ?", [meeting_id]
            ).fetchone()
            if row is None:
                continue
            evidence = "text_original, language" if check_mode(conn, None) == "english" else "NULL, NULL"
            utterances = conn.execute(
                f"SELECT speaker, start_seconds, text, {evidence} "
                "FROM utterances WHERE meeting_id = ? ORDER BY position", [meeting_id],
            ).fetchall()
            return {
                "meeting_id": meeting_id,
                "title": row[0] or meeting_id,
                "utterances": [
                    {
                        "speaker": display_speaker(speaker),
                        "start_seconds": start,
                        "time": format_time(start),
                        "text": text,
                        "text_original": original,
                        "language": language,
                    }
                    for speaker, start, text, original, language in utterances
                ],
            }
    raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)


def _load_meeting(
    index_dir: Path, meeting_id: str, config: Config | None = None, collection: str | None = None
) -> dict:
    """Return the API-002 meeting or raise the 404 or 503 HTTPException; JSON route and page share it."""
    # FastAPI has already decoded the URL segment.
    try:
        check_name(meeting_id)
    except ValueError:
        raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND) from None
    try:
        if config is not None:
            return _store_meeting(index_dir, config, meeting_id, collection)
        if collection is not None:
            raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)
        index = load_index(index_dir)
        if not isinstance(index, dict) or index.get("version") != FORMAT_VERSION:
            raise SearchError("unsupported index format")
        meetings = index["meetings"]
        if not isinstance(meetings, list):
            raise SearchError("invalid meeting list")
        for row in meetings:
            stored_id = row["meeting_id"]
            if not isinstance(stored_id, str):
                raise SearchError("invalid meeting id")
            if stored_id != meeting_id:
                continue
            title, utterances = row["title"], row["utterances"]
            if title is not None and not isinstance(title, str):
                raise SearchError("invalid meeting title")
            if not isinstance(utterances, list):
                raise SearchError("invalid utterance list")
            return {
                "meeting_id": meeting_id,
                "title": title or meeting_id,
                "utterances": [_format_utterance(utterance) for utterance in utterances],
            }
    except _INDEX_ERRORS:
        # One fixed message: the SearchError text can hold the path and the OS error.
        raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
    raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)


def create_app(index_dir: Path | None = None, *, config: Config | None = None) -> FastAPI:
    """Build the app. It never reads the disk here; the index is loaded on each request."""
    app = FastAPI(title="mnv API")
    if index_dir is None:
        index_dir = config.index_dir if config else DEFAULT_INDEX_DIR
    if (
        config and not config.collections and config.requested_mode != "english"
        and not store_file(index_dir).exists() and (index_dir / INDEX_FILE).is_file()
    ):
        config = None
    # Lazy: mnv.web imports this module for the lookups, so a top-level import would be a cycle.
    from mnv.web import register_meeting_page, register_search_page

    @app.get("/api/search")
    def api_search(response: Response, q: str | None = None, k: str | None = None) -> list[dict]:
        if q is None or not q.strip():
            raise HTTPException(status_code=400, detail=BAD_QUERY)
        limit = parse_k(k)
        try:
            results, question = _search_results(index_dir, q, limit, config)
            if question is not None and not results:
                # Preserve the list response even when there is no hit to carry the question.
                response.headers["X-MNV-Question"] = quote(json.dumps(question.payload()), safe="")
            return results
        except _INDEX_ERRORS:
            # Never forward the exception: its text can hold the path or the OS error.
            raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None

    register_search_page(app, index_dir, config)

    @app.get("/api/meetings/{meeting_id}")
    def api_meeting(meeting_id: str, collection: str | None = None) -> dict:
        return _load_meeting(index_dir, meeting_id, config, collection)

    register_meeting_page(app, index_dir, config)

    return app
