"""HTML pages for the web UI: the meeting page (WEB-002).

The requirement text lives in openspec/changes/add-web-ui/specs/web/spec.md.
This module only builds strings; it imports nothing from the mnv package.
"""

from html import escape

_STYLE = """
body {
  font-family: system-ui, sans-serif;
  max-width: 48rem;
  margin: 2rem auto;
  padding: 0 1rem;
  overflow-wrap: anywhere;
}
ol.utterances { list-style: none; padding: 0; }
li.utterance { margin: 0.5rem 0; }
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


def render_meeting(meeting: dict) -> str:
    """The meeting page: the title and every utterance in the given order, text in full."""
    title = meeting["title"]
    items = "\n".join(
        f'<li class="utterance" data-seconds="{int(u["start_seconds"])}">'
        f'<span class="time">{escape(u["time"])}</span> '
        f'<span class="speaker">{escape(u["speaker"])}</span> '
        f'<span class="text">{escape(u["text"])}</span>'
        "</li>"
        for u in meeting["utterances"]
    )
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
