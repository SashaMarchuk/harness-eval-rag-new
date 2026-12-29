"""HTML pages for the web UI: the search page (WEB-001), the meeting page (WEB-002) and the
link that opens a meeting at a cited utterance (WEB-003).

The requirement text lives in openspec/specs/web/spec.md.
register_search_page and register_meeting_page add the page routes to the one app that
mnv.api.create_app builds; the store lookups they call come from mnv.api.
"""

from html import escape
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from mnv.api import (
    _INDEX_ERRORS,
    DEFAULT_K,
    INDEX_UNAVAILABLE,
    MEETING_NOT_FOUND,
    QUERY_TOO_LONG,
    _load_meeting,
    _search_results,
)
from mnv.config import Config
from mnv.search import MAX_QUERY_CHARS
from mnv.translation import Question

# Search page message when nothing matches (WEB-001); the CLI keeps its own NO_MATCH_MESSAGE.
NO_MATCHES = "No matches found."

# The first utterance of each second gets the id ANCHOR_PREFIX + seconds. A link to that id
# makes the browser scroll there and apply the highlight rule below; no script is needed.
ANCHOR_PREFIX = "t-"

_STYLE = """
body {
  font-family: system-ui, sans-serif;
  max-width: 48rem;
  margin: 2rem auto;
  padding: 0 1rem;
  overflow-wrap: anywhere;
}
ol.utterances { list-style: none; padding: 0; }
li.utterance { margin: 0.5rem 0; scroll-margin-top: 1rem; }
li.utterance:target { background: #fff3b0; outline: 2px solid #1a1a1a; outline-offset: 2px; }
.time { color: #666; font-variant-numeric: tabular-nums; }
.speaker { font-weight: bold; }
h1, .speaker, .text { white-space: pre-wrap; }
"""


def _page(title: str, body: str) -> str:
    """One complete HTML document; title is escaped here, body must already be safe."""
    return (
        "<!doctype html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{escape(title)}</title>\n"
        f"<style>{_STYLE}</style>\n"
        "</head>\n"
        f"<body>\n{body}\n</body>\n"
        "</html>\n"
    )


def utterance_anchor(seconds: int) -> str:
    """The id of the utterance that starts at this second."""
    return f"{ANCHOR_PREFIX}{int(seconds)}"


def meeting_href(meeting_id: str, seconds: int | None, collection: str | None = None) -> str:
    """The root-relative link to a meeting page at the utterance that starts at this second.

    An untimed hit (seconds None) links to the meeting page without a fragment (ING-002).
    """
    page = f"/meetings/{quote(meeting_id, safe='')}"
    if collection is not None:
        page += f"?collection={quote(collection, safe='')}"
    if seconds is None:
        return page
    return f"{page}#{utterance_anchor(seconds)}"


def _source_text(row: dict) -> str:
    text = escape(row["text"])
    if not row.get("language"):
        return f'<span class="text">{text}</span>'
    original = row["text_original"]
    language = escape(row["language"])
    if not original or original == row["text"]:
        return f'<span class="text">{text}</span> {language}'
    return (
        f'<span class="text">{escape(original)}</span> ({language})'
        f'<br><span class="text" lang="en">{text}</span>'
    )


def render_meeting(meeting: dict) -> str:
    """The meeting page: the title and every utterance in the given order, text in full.

    Only the first utterance of each second, in the given order, carries an id. An untimed
    utterance (start None) has neither an id nor a data-seconds attribute (ING-002).
    """
    title = meeting["title"]
    seen: set[int] = set()
    lines = []
    for u in meeting["utterances"]:
        attributes = ""
        if u["start_seconds"] is not None:
            seconds = int(u["start_seconds"])
            if seconds not in seen:
                seen.add(seconds)
                attributes = f' id="{utterance_anchor(seconds)}"'
            attributes += f' data-seconds="{seconds}"'
        text = _source_text(u)
        lines.append(
            f'<li class="utterance"{attributes}>'
            f'<span class="time">{escape(u["time"])}</span> '
            f'<span class="speaker">{escape(u["speaker"])}</span> '
            f"{text}"
            "</li>"
        )
    items = "\n".join(lines)
    body = f'<h1>{escape(title)}</h1>\n<ol class="utterances">\n{items}\n</ol>'
    return _page(title, body)


def _message_page(heading: str, message: str) -> str:
    return _page(heading, f'<h1>{escape(heading)}</h1>\n<p class="message">{escape(message)}</p>')


def render_not_found(message: str) -> str:
    """The 404 page: a fixed heading and message; it never shows the requested id."""
    return _message_page("Not found", message)


def render_unavailable(message: str) -> str:
    """The 503 page: a fixed heading and message; it never shows exception text."""
    return _message_page("Index unavailable", message)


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
    link = meeting_href(result["meeting_id"], result["start_seconds"], result.get("collection"))
    href = escape(link, quote=True)
    snippet = _source_text(result) if result.get("language") else escape(result["snippet"])
    return (
        '<li class="result">'
        f'<span class="title"><a href="{href}">{escape(result["title"])}</a></span>'
        f'<span class="speaker">{escape(result["speaker"])}</span>'
        f'<span class="time">{escape(result["time"])}</span>'
        f'<p class="snippet">{snippet}</p>'
        "</li>"
    )


def _render_page(
    q: str, results: list[dict] | None = None, message: str | None = None,
    question: Question | None = None,
) -> str:
    """The whole search page: the form with q echoed escaped, then the message or results."""
    notice = f'<p class="message">{escape(message)}</p>' if message else ""
    forms = "".join(f"<p>{escape(line)}</p>" for line in question.lines()) if question else ""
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
        f"{forms}"
        f"{notice}"
        f"{listing}"
        "</body></html>"
    )


def register_search_page(app: FastAPI, index_dir: Path, config: Config) -> None:
    """Add the search page GET / (WEB-001) to app; the store is read on each request."""

    @app.get("/", response_class=HTMLResponse)
    def index_page(q: str | None = None) -> HTMLResponse:
        if q is not None and len(q) > MAX_QUERY_CHARS:
            return HTMLResponse(_render_page("", message=QUERY_TOO_LONG), status_code=400)
        # A blank query shows the plain page and never reads the store.
        if q is None or not q.strip():
            return HTMLResponse(_render_page(""))
        try:
            results, question = _search_results(index_dir, q, DEFAULT_K, config)
        except _INDEX_ERRORS:
            # Never show the exception: its text can hold the path or the OS error.
            return HTMLResponse(_render_page(q, message=INDEX_UNAVAILABLE), status_code=503)
        return HTMLResponse(_render_page(q, results, None if results else NO_MATCHES, question))


def register_meeting_page(app: FastAPI, index_dir: Path, config: Config) -> None:
    """Add the meeting page GET /meetings/{meeting_id} (WEB-002) to app."""

    @app.get("/meetings/{meeting_id}", response_class=HTMLResponse)
    def meeting_page(meeting_id: str, collection: str | None = None) -> HTMLResponse:
        try:
            meeting = _load_meeting(index_dir, meeting_id, config, collection)
        except HTTPException as exc:
            # Fixed pages only: never the id, exc.detail or any exception text.
            if exc.status_code == 404:
                return HTMLResponse(render_not_found(MEETING_NOT_FOUND), status_code=404)
            return HTMLResponse(render_unavailable(INDEX_UNAVAILABLE), status_code=503)
        return HTMLResponse(render_meeting(meeting))
