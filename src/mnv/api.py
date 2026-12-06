"""HTTP API over the saved index: search (API-001) and one meeting (API-002), plus the search
page (WEB-001).

The requirement text lives in openspec/changes/add-web-ui/specs/api/spec.md and
openspec/changes/add-web-ui/specs/web/spec.md.
"""

import re
from collections import Counter
from html import escape
from math import isfinite
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from mnv.index import DEFAULT_INDEX_DIR, FORMAT_VERSION, K1, TOKENIZER, B
from mnv.search import Hit, SearchError, format_time, load_index, search
from mnv.web import meeting_href, render_meeting, render_not_found, render_unavailable

MEETING_NOT_FOUND = "meeting not found"

INDEX_UNAVAILABLE = "the search index is missing or unreadable; build it with: mnv index <folder>"
# Search page message when nothing matches (WEB-001); the CLI keeps its own NO_MATCH_MESSAGE.
NO_MATCHES = "No matches found."
DEFAULT_K = 5
MAX_K = 20
BAD_QUERY = "q is required and must not be empty"
BAD_K = f"k must be a whole number from 1 to {MAX_K}"
# Only ASCII digits (\d also matches non-ASCII digits), at most 9, so int() never gets a huge string.
_K_RE = re.compile(r"[0-9]{1,9}")
# JSON escapes can decode to lone surrogates that cannot be rendered as UTF-8.
_SURROGATE_RE = re.compile(r"[\ud800-\udfff]")
# /api/search and the search page catch exactly this set of index errors.
_INDEX_ERRORS = (SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError)


def parse_k(raw: str | None) -> int:
    """Return the number of results to serve; anything but a whole number 1..MAX_K is a 400."""
    if raw is None:
        return DEFAULT_K
    if _K_RE.fullmatch(raw) is None or not 1 <= int(raw) <= MAX_K:
        raise HTTPException(status_code=400, detail=BAD_K)
    return int(raw)


def result_fields(hit: Hit, title: str | None) -> dict:
    """One search result with the six API-001 fields; a missing title is the meeting id."""
    return {
        "meeting_id": hit.meeting_id,
        "title": title or hit.meeting_id,
        "speaker": hit.speaker,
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
            or not _valid_time(chunk["start_seconds"])
            or not _valid_text(chunk["text"])
            or not isinstance(speakers, list)
            or not speakers
            or not all(_valid_text(speaker) for speaker in speakers)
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


def _search_results(index_dir: Path, q: str, limit: int) -> list[dict]:
    """Load and check the index, rank q and return the result fields of the best hits."""
    index = load_index(index_dir)
    titles = _index_titles(index)
    hits = search(index, q, limit)
    return [result_fields(hit, titles[hit.meeting_id]) for hit in hits]


_PAGE_STYLE = (
    "body{font-family:sans-serif;max-width:40rem;margin:2rem auto;padding:0 1rem}"
    "input[type=search]{box-sizing:border-box;width:20rem;max-width:100%}"
    ".results{padding-left:1.2rem}"
    ".result{margin-bottom:1rem}"
    ".time{color:#555;margin-left:.5rem}"
    ".speaker{margin-left:.5rem}"
)


def _render_result(result: dict) -> str:
    """One result as a list item; every value is escaped and the title links to the meeting page
    at the cited second (WEB-003)."""
    href = escape(meeting_href(result["meeting_id"], result["start_seconds"]), quote=True)
    return (
        '<li class="result">'
        f'<span class="title"><a href="{href}">{escape(result["title"])}</a></span>'
        f'<span class="speaker">{escape(result["speaker"])}</span>'
        f'<span class="time">{escape(result["time"])}</span>'
        f'<p class="snippet">{escape(result["snippet"])}</p>'
        "</li>"
    )


def _render_page(q: str, results: list[dict] | None = None, message: str | None = None) -> str:
    """The whole search page: the form with q echoed escaped, then the message or results."""
    notice = f'<p class="message">{escape(message)}</p>' if message else ""
    listing = ""
    if results:
        items = "".join(_render_result(result) for result in results)
        listing = f'<ol class="results">{items}</ol>'
    return (
        "<!doctype html>"
        '<html lang="en">'
        '<head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Search meetings</title>"
        f"<style>{_PAGE_STYLE}</style></head>"
        "<body><h1>Search meetings</h1>"
        '<form method="get" action="/">'
        '<label for="q">Search</label> '
        f'<input type="search" id="q" name="q" value="{escape(q, quote=True)}"> '
        '<button type="submit">Search</button>'
        "</form>"
        f"{notice}"
        f"{listing}"
        "</body></html>"
    )


def _format_utterance(row: dict) -> dict:
    speaker, start, text = row["speaker"], row["start_seconds"], row["text"]
    if not isinstance(speaker, str) or type(start) is not int or not isinstance(text, str):
        raise SearchError("invalid utterance fields")
    return {"speaker": speaker, "start_seconds": start, "time": format_time(start), "text": text}


def _load_meeting(index_dir: Path, meeting_id: str) -> dict:
    """Return the API-002 meeting or raise the 404 or 503 HTTPException; JSON route and page share it."""
    try:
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
    except (SearchError, KeyError, TypeError):
        # One fixed message: the SearchError text can hold the path and the OS error.
        raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
    raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)


def create_app(index_dir: Path = DEFAULT_INDEX_DIR) -> FastAPI:
    """Build the app. It never reads the disk here; the index is loaded on each request."""
    app = FastAPI(title="mnv API")

    @app.get("/api/search")
    def api_search(q: str | None = None, k: str | None = None) -> list[dict]:
        if q is None or not q.strip():
            raise HTTPException(status_code=400, detail=BAD_QUERY)
        limit = parse_k(k)
        try:
            return _search_results(index_dir, q, limit)
        except _INDEX_ERRORS:
            # Never forward the exception: its text can hold the path or the OS error.
            raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None

    @app.get("/", response_class=HTMLResponse)
    def index_page(q: str | None = None) -> HTMLResponse:
        # A blank query shows the plain page and never reads the index.
        if q is None or not q.strip():
            return HTMLResponse(_render_page(""))
        try:
            results = _search_results(index_dir, q, DEFAULT_K)
        except _INDEX_ERRORS:
            # Never show the exception: its text can hold the path or the OS error.
            return HTMLResponse(_render_page(q, message=INDEX_UNAVAILABLE), status_code=503)
        if not results:
            return HTMLResponse(_render_page(q, message=NO_MATCHES))
        return HTMLResponse(_render_page(q, results))

    @app.get("/api/meetings/{meeting_id}")
    def api_meeting(meeting_id: str) -> dict:
        return _load_meeting(index_dir, meeting_id)

    @app.get("/meetings/{meeting_id}", response_class=HTMLResponse)
    def meeting_page(meeting_id: str) -> HTMLResponse:
        try:
            meeting = _load_meeting(index_dir, meeting_id)
        except HTTPException as exc:
            # Fixed pages only: never the id, exc.detail or any exception text.
            if exc.status_code == 404:
                return HTMLResponse(render_not_found(MEETING_NOT_FOUND), status_code=404)
            return HTMLResponse(render_unavailable(INDEX_UNAVAILABLE), status_code=503)
        return HTMLResponse(render_meeting(meeting))

    return app
