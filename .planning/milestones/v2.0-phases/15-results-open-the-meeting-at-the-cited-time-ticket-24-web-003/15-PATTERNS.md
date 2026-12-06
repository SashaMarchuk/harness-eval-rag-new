# Phase 15: Results open the meeting at the cited time (WEB-003) - Pattern Map

**Mapped:** 2026-12-06
**Files analyzed:** 4 modified (0 new)
**Analogs found:** 4 / 4 (all in-file or sibling; all git-tracked)

## File Classification

| Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---------------|------|-----------|----------------|---------------|
| `src/mnv/web.py` (add `utterance_anchor`, `meeting_href`; id in `render_meeting`; `:target` in `_STYLE`) | utility + SSR renderer | transform | itself (`render_meeting`, `_STYLE`, `_page`) | exact |
| `src/mnv/api.py` (`_render_result` links title; import) | SSR renderer | request-response | itself (`_render_result`, line 169-178; import line 19) | exact |
| `tests/test_web.py` (replace `test_results_have_no_links`; add link tests; `PageParser.links`) | test | request-response | itself (`PageParser`, `many_client`, `client` fixture) | exact |
| `tests/test_web_meeting.py` (id, same-second, `:target` tests) | test | request-response | itself (`MeetingPage`, same-second test line 290-309) | exact |

## Pattern Assignments

### `src/mnv/web.py` (utility, transform)

**Analog:** same file. Stdlib only; module docstring says it imports nothing from `mnv` (keep that).

**Imports** (line 7): `from html import escape`. Add `from urllib.parse import quote` next to it.

**Current render_meeting** (lines 41-53), to be turned into a loop with a `seen` set:
```python
items = "\n".join(
    f'<li class="utterance" data-seconds="{int(u["start_seconds"])}">'
    f'<span class="time">{escape(u["time"])}</span> '
    f'<span class="speaker">{escape(u["speaker"])}</span> '
    f'<span class="text">{escape(u["text"])}</span>'
    "</li>"
    for u in meeting["utterances"]
)
body = f'<h1>{escape(title)}</h1>\n<ol class="utterances">\n{items}\n</ol>'
```
Keep the inner span markup byte-identical. Put `id` between `class` and `data-seconds`; only the first utterance of each second gets it (D-05). The final join, `body` and `_page(title, body)` stay as they are.

**Style** (lines 17-21): replace line 18 `li.utterance { margin: 0.5rem 0; }` with the margin + `scroll-margin-top` rule and add a `li.utterance:target { background: #fff3b0; outline: ...}` rule. No `url(` and no `@import` (an existing test forbids both).

**Helpers to add** (from RESEARCH Pattern 1): `utterance_anchor(seconds) -> "t-<int>"`, `meeting_href(meeting_id, seconds) -> "/meetings/" + quote(id, safe="") + "#" + anchor`.

---

### `src/mnv/api.py` (SSR renderer, request-response)

**Analog:** same file.

**Import** (line 19): `from mnv.web import render_meeting, render_not_found, render_unavailable`. Add `meeting_href`, keep names sorted for ruff.

**Current code** (lines 169-178):
```python
def _render_result(result: dict) -> str:
    """One result as a list item; every value is escaped, nothing is a link."""
    return (
        '<li class="result">'
        f'<span class="title">{escape(result["title"])}</span>'
        ...
```
Change: compute `href = escape(meeting_href(result["meeting_id"], result["start_seconds"]), quote=True)`. Wrap only the title text: `<span class="title"><a href="{href}">{escape(...)}</a></span>`. Update the docstring (it says "nothing is a link"). Leave the other spans alone. Do not touch `result_fields`, `_format_utterance`, or the meeting routes (API tests must pass unchanged).

---

### `tests/test_web.py` (test, request-response)

**Analog:** same file.

**Parser to extend** (lines 21-66): `PageParser.handle_starttag` stores attrs in `attributes = dict(attrs)` and counts tags. Add `self.links: list[dict] = []` and, in `handle_starttag`, `if tag == "a": self.links.append(attributes)`. The field collector keys on `class`, so text inside an inner `<a>` still lands in `results[i]["title"]`.

**Test to replace** (lines 243-250):
```python
def test_results_have_no_links(client):
    root = client.get("/")
    found = client.get("/", params={"q": "status page"})

    assert parse_page(found.text).results
    for response in (root, found):
        assert parse_page(response.text).tags["a"] == 0
        assert "<a " not in response.text
```
New version: root has 0 `<a>`; the results page has exactly one `<a>` per result and each href equals `meeting_href(...)` for that result. Say in the SUMMARY that WEB-003 reversed the old premise.

**Fixtures:** `client` (index of `DATA_DIR`) and `many_client` (builds an index with `build_index`/`save_index`; imports `Chunk`, `INDEX_FILE`, `build_index`, `index_folder`, `save_index` at lines 15-16). Use `many_client`-style for the `00:01:02` scenario (chunk starting at 62 s), because the sample data has no chunk at 62 s (chunk starts are 5 and 181 for weekly-sync). Real-data test: query `verification link` gives hrefs `#t-5` and `#t-181`.

---

### `tests/test_web_meeting.py` (test, request-response)

**Analog:** same file.

**Parser:** `MeetingPage.handle_starttag` keeps every tag in `attrs_by_tag: list[tuple[str, dict]]`, so `id` is readable with no parser change (use `[a for t, a in page.attrs_by_tag if t == "li" and "id" in a]`). `utterances` tuples stay `(seconds, time, speaker, text)`.

**Same-second fixture to copy** (lines 290-309):
```python
folder = tmp_path / "t"
folder.mkdir()
write(folder / "s.txt", ["# S", "[00:00:10] A: first at ten", "[00:00:10] A: second at ten", "[00:00:10] B: third at ten"])
page = parse(client_for(folder, tmp_path).get("/meetings/s"))
```
Assert exactly one `id="t-10"`, and that it is on the first utterance (compare to `data-seconds` and order, or check the raw text order). Helpers: `write`, `client_for`, `parse`, `client` fixture.

**CSS tests:** assert on `response.text` that `li.utterance:target` appears with `background` and `outline`. Follow the style of `test_meeting_page_loads_nothing_external` (lines ~371-385) and keep it passing.

**Id with special characters:** copy the way `test_meeting_id_in_fallback_title_is_escaped` (line ~223) creates odd file names; use `a b#c%d?e`, and `&`, `<`, `"` if the OS accepts them.

## Shared Patterns

### Escape every value
**Source:** `src/mnv/api.py` (`escape(...)` on every field) and `src/mnv/web.py`. **Apply to:** the new href attribute (`escape(..., quote=True)` after `quote(id, safe="")`). The fragment comes from `int()` only.

### Error pages never echo the id
**Source:** `src/mnv/web.py` `render_not_found`, `render_unavailable` (lines 60-67). Unchanged; do not touch.

### Lint
`uv run ruff check .`, line length 100. Comments in English.

## No Analog Found

None. No browser or JS test framework exists, and none is allowed (D-07). The PR screenshot (D-10) is a manual step, not a file.

## Metadata

**Analog search scope:** `src/mnv/`, `tests/` (git-tracked files only; none is an install mirror).
**Files scanned:** web.py, api.py (169-211), test_web.py (1-70, 236-252), test_web_meeting.py (1-100, 285-312).
**Pattern extraction date:** 2026-12-06
