"""HTTP API over the layer store: search (API-001) and one meeting (API-002).

The requirement text lives in openspec/specs/api/spec.md.
create_app also adds the page routes from mnv.web to the same app.
"""

import json
import re
from contextlib import ExitStack, closing
from pathlib import Path
from urllib.parse import quote

import duckdb
from fastapi import FastAPI, HTTPException, Response

from mnv.config import Config, ConfigError, load_config
from mnv.embeddings import ModelLoadError
from mnv.find import open_find_store, resolve_stores, search_configured, store_directory
from mnv.path_checks import check_name
from mnv.providers import ProviderError
from mnv.search import MAX_QUERY_CHARS, SearchError, display_speaker, format_time, make_snippet
from mnv.store import StoreError, StoreMismatch, check_mode
from mnv.translation import Question

MEETING_NOT_FOUND = "meeting not found"

INDEX_UNAVAILABLE = "the search store is missing or unreadable; build it with: mnv ingest <folder>"
INDEX_MISMATCH = "the search store does not match the configured embedder or language mode; rebuild it with: {}"
DEFAULT_K = 5
MAX_K = 20
BAD_QUERY = "q is required and must not be empty"
QUERY_TOO_LONG = f"q must be at most {MAX_QUERY_CHARS} characters"
BAD_K = f"k must be a whole number from 1 to {MAX_K}"
# Only ASCII digits (\d also matches non-ASCII digits), at most 9, so int() never gets a huge string.
_K_RE = re.compile(r"[0-9]{1,9}")
# Never expose paths, provider errors or transcript text in an error response.
_INDEX_ERRORS = (
    SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError,
    ConfigError, StoreError, ModelLoadError, ProviderError, duckdb.Error,
)


def index_error(error: Exception) -> str:
    """The text of a 503. A mismatch names the command, without a path."""
    if isinstance(error, StoreMismatch):
        # Without a collection the page serves the default store, which the plain command rebuilds.
        return INDEX_MISMATCH.format(error.collection or "mnv rebuild")
    return INDEX_UNAVAILABLE


def parse_k(raw: str | None) -> int:
    """Return the number of results to serve; anything but a whole number 1..MAX_K is a 400."""
    if raw is None:
        return DEFAULT_K
    if _K_RE.fullmatch(raw) is None or not 1 <= int(raw) <= MAX_K:
        raise HTTPException(status_code=400, detail=BAD_K)
    return int(raw)


def _validate_citation(speaker: str | None, start: int | None) -> None:
    if speaker is not None and not isinstance(speaker, str):
        raise SearchError("invalid speaker")
    if start is not None and (type(start) is not int or start < 0):
        raise SearchError("invalid start time")


def _citation(speaker: str | None, start: int | None) -> dict:
    """A missing speaker is Unknown. A missing time stays null (ING-002)."""
    _validate_citation(speaker, start)
    return {
        "speaker": display_speaker(speaker),
        "start_seconds": start,
        "time": format_time(start),
    }


def _search_results(
    index_dir: Path, q: str, limit: int, config: Config
) -> tuple[list[dict], Question]:
    """Serve the same ranked windows and citations as the default find command."""
    hits, question = search_configured(config, q, limit, index_dir=index_dir)
    results = []
    for hit in hits:
        if not hit.speakers or not all(s is None or isinstance(s, str) for s in hit.speakers):
            raise SearchError("invalid window speakers")
        if not isinstance(hit.title, str) or not isinstance(hit.text, str):
            raise SearchError("invalid window text")
        _validate_citation(hit.speakers[0], hit.start_seconds)
        citation = hit.citation
        if citation is None or type(citation.position) is not int:
            raise SearchError("invalid window citation")
        result = {
            "meeting_id": hit.meeting_id,
            "title": hit.title or hit.meeting_id,
            "position": citation.position,
            **_citation(citation.speaker, citation.start_seconds),
            "snippet": make_snippet(citation.text),
        }
        if len(config.collections) > 1:
            result["collection"] = hit.collection
        if citation.language or question.status != "multilingual":
            result.update(
                text=citation.text, text_original=citation.text_original, language=citation.language,
                **question.payload(),
            )
        results.append(result)
    return results, question


def _store_meeting(
    index_dir: Path, config: Config, meeting_id: str, collection: str | None, *, positions: bool
) -> dict:
    """Read the same source rows as the store search, without loading a model."""
    with ExitStack() as stack:
        stores = [
            stack.enter_context(closing(open_find_store(ref)))
            for ref in resolve_stores(config, index_dir=index_dir)
            if collection is None or ref.collection == collection
        ]
        for conn in stores:
            row = conn.execute(
                "SELECT title FROM meetings WHERE meeting_id = ?", [meeting_id]
            ).fetchone()
            if row is None:
                continue
            if not isinstance(row[0], str):
                raise SearchError("invalid meeting title")
            translated = check_mode(conn, None) == "english"
            evidence = "text_original, language" if translated else "NULL, NULL"
            utterances = conn.execute(
                f"SELECT position, speaker, start_seconds, text, {evidence} "
                "FROM utterances WHERE meeting_id = ? ORDER BY position", [meeting_id],
            ).fetchall()
            rows = []
            for position, speaker, start, text, original, language in utterances:
                if not isinstance(text, str):
                    raise SearchError("invalid utterance text")
                item = {**_citation(speaker, start), "text": text}
                if positions:
                    if type(position) is not int:
                        raise SearchError("invalid utterance position")
                    item["position"] = position
                if translated:
                    item.update(text_original=original, language=language)
                rows.append(item)
            return {"meeting_id": meeting_id, "title": row[0] or meeting_id, "utterances": rows}
    raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)


def _load_meeting(
    index_dir: Path, meeting_id: str, config: Config, collection: str | None = None,
    *, positions: bool = False,
) -> dict:
    """Return the API-002 meeting or raise the 404 or 503 HTTPException; JSON route and page share it."""
    # FastAPI has already decoded the URL segment.
    try:
        check_name(meeting_id)
    except ValueError:
        raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND) from None
    try:
        return _store_meeting(index_dir, config, meeting_id, collection, positions=positions)
    except _INDEX_ERRORS as exc:
        raise HTTPException(status_code=503, detail=index_error(exc)) from None


def create_app(index_dir: Path | None = None, *, config: Config | None = None) -> FastAPI:
    """Resolve the configuration now and open stores only when a request needs them."""
    app = FastAPI(title="mnv API")
    if config is None:
        config = load_config()
    index_dir = store_directory(config, index_dir)
    # Lazy: mnv.web imports this module for the lookups, so a top-level import would be a cycle.
    from mnv.web import register_meeting_page, register_search_page

    @app.get("/api/search")
    def api_search(response: Response, q: str | None = None, k: str | None = None) -> list[dict]:
        if q is not None and len(q) > MAX_QUERY_CHARS:
            raise HTTPException(status_code=400, detail=QUERY_TOO_LONG)
        if q is None or not q.strip():
            raise HTTPException(status_code=400, detail=BAD_QUERY)
        limit = parse_k(k)
        try:
            results, question = _search_results(index_dir, q, limit, config)
            if not results and question.status != "multilingual":
                # Preserve the list response even when there is no hit to carry the question.
                response.headers["X-MNV-Question"] = quote(json.dumps(question.payload()), safe="")
            return results
        except _INDEX_ERRORS as exc:
            # Never forward the exception: its text can hold the path or the OS error.
            raise HTTPException(status_code=503, detail=index_error(exc)) from None

    register_search_page(app, index_dir, config)

    @app.get("/api/meetings/{meeting_id}")
    def api_meeting(meeting_id: str, collection: str | None = None) -> dict:
        return _load_meeting(index_dir, meeting_id, config, collection)

    register_meeting_page(app, index_dir, config)

    return app
