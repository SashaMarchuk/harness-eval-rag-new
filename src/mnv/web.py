"""HTML pages for the web UI: the meeting page (WEB-002) and the link that opens it at a
cited utterance (WEB-003).

The requirement text lives in openspec/changes/add-web-ui/specs/web/spec.md.
This module only builds strings; it imports nothing from the mnv package.
"""

from html import escape
from urllib.parse import quote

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


def meeting_href(meeting_id: str, seconds: int) -> str:
    """The root-relative link to a meeting page at the utterance that starts at this second."""
    return f"/meetings/{quote(meeting_id, safe='')}#{utterance_anchor(seconds)}"


def render_meeting(meeting: dict) -> str:
    """The meeting page: the title and every utterance in the given order, text in full.

    Only the first utterance of each second, in the given order, carries an id.
    """
    title = meeting["title"]
    seen: set[int] = set()
    lines = []
    for u in meeting["utterances"]:
        seconds = int(u["start_seconds"])
        anchor = ""
        if seconds not in seen:
            seen.add(seconds)
            anchor = f' id="{utterance_anchor(seconds)}"'
        lines.append(
            f'<li class="utterance"{anchor} data-seconds="{seconds}">'
            f'<span class="time">{escape(u["time"])}</span> '
            f'<span class="speaker">{escape(u["speaker"])}</span> '
            f'<span class="text">{escape(u["text"])}</span>'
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
