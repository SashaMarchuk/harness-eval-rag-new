# Phase 17: Meeting page /meetings/<id> (WEB-002) - Research

**Researched:** 2026-12-06
**Domain:** Server-rendered HTML page in an existing FastAPI app (stdlib only)
**Confidence:** HIGH

## Summary

The page needs no new dependency. `jinja2` is not in `uv.lock`; the only web packages locked are `fastapi 0.165.2`, `starlette 1.10.0` and (dev) `httpx2 2.18.0` [VERIFIED: uv.lock lines 50-51, 90-91, 390-391 via grep of `name = ...`]. Build the HTML with stdlib `html.escape` and return `fastapi.responses.HTMLResponse` (default `media_type` is `text/html`, confirmed by running it; Starlette adds `; charset=utf-8`). `pyproject.toml` stays untouched.

The API-002 lookup lives inline in the `api_meeting` route (`src/mnv/api.py:167-195`). Extract its body into a module-level helper that returns the meeting dict or raises the same `HTTPException` (503 `INDEX_UNAVAILABLE` / 404 `MEETING_NOT_FOUND`). The JSON route becomes a one-line call to the helper, so JSON bodies are byte-for-byte unchanged. The HTML route calls the same helper and catches `HTTPException` locally to render an HTML 404 or 503 page. No global exception handler, so every `/api/*` error keeps FastAPI's `{"detail": ...}` body.

**Primary recommendation:** add `_load_meeting(index_dir, meeting_id) -> dict` to `api.py` (moved code, no behaviour change); put all HTML building in a new pure module `src/mnv/web.py`; add one `@app.get("/meetings/{meeting_id}")` route that catches `HTTPException` and returns `HTMLResponse(status_code=exc.status_code)`.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01: One data source.** The page reads the meeting through the same code as `GET /api/meetings/<id>` (API-002, phase 12, `src/mnv/api.py`). Do not build a second loader or re-read transcript files. Extracting the lookup from the `api_meeting` route into a shared helper is allowed, as long as `tests/test_api_meeting.py` keeps passing unchanged.
- **D-02: Picked by URL only.** `/meetings/<id>`, `<id>` = transcript file name without extension. No meeting list or index page.
- **D-03: Each line shows speaker, time as `hh:mm:ss`, and text**, in the order API-002 returns them. Whole transcript on one page; no pagination.
- **D-04: The page shows the meeting title.** No title means the meeting id, as API-002 already returns it (`title or meeting_id`).
- **D-05: An unknown id gives an HTML 404 page** (HTTP status 404).
- **D-06: Done means the WEB-002 scenario works** (`/meetings/2026-11-10-product-review` shows title and every utterance with speaker and time) and D-05 holds. Server-rendered; no loading state; no login.
- **D-07: A missing or damaged index keeps the reused API-002 behaviour:** HTTP 503 with the fixed `INDEX_UNAVAILABLE` message, never the exception text.
- **D-08: Transcript text is untrusted.** Title, speaker and text must be HTML-escaped.

### Claude's Discretion
- How the HTML is rendered (stdlib `html.escape` or a template library); prefer no new dependency.
- Exact markup and minimal styling, element ids/classes. Keep markup simple so WEB-003 can later target an utterance by its time.
- How the PR screenshot (PRC-001) is produced (ui-check/ship step, not execution).

### Deferred Ideas (OUT OF SCOPE)
None. Out of scope: WEB-001 search page (ticket 22), WEB-003 scroll/highlight (ticket 24), meeting list, pagination, login, loading state, any change to the JSON API contract.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| WEB-002 | HTML page at `/meetings/<id>` with meeting title and every utterance with speaker and time, in order (full text: `openspec/changes/add-web-ui/specs/web/spec.md`) | Shared `_load_meeting` helper + `web.render_meeting`; HTML 404/503 pages; tests in `tests/test_web_meeting.py` |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Keep it small and deterministic: no API keys, no network calls, no embeddings.
- Every change comes with tests. Never skip or weaken a test. `tests/test_api_meeting.py` and `tests/test_api.py` must pass unchanged.
- Do only what the ticket asks; extra ideas go in a new ticket.
- PRs and code comments in English.
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .` (line length 100, `pyproject.toml`).
- Requirement text lives only in `openspec/`; do not restate it, do not edit `openspec/`. Implement through GSD. Executors read `openspec/changes/add-web-ui/specs/web/spec.md` before planning. `<canonical_refs>` for plans: `proposal.md`, delta specs `web/spec.md`, `api/spec.md`, `contributing/spec.md` (no `design.md` exists).
- No project skills found (`.claude/skills`, `.agents/skills` absent).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Find meeting in saved index, 404/503 decision | API / Backend (`api.py` helper) | — | One source of truth shared by JSON and HTML (D-01) |
| Build HTML (escape, markup) | Frontend Server (SSR, `web.py`) | — | Server-rendered; no client JS |
| Persistence | Database / Storage (`index.json`, read per request) | — | Already done by `load_index` |
| Time format `hh:mm:ss` | API helper (`format_time` via `_format_utterance`) | — | Reuse; do not reformat in HTML |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastapi | 0.165.2 (locked) | App, `HTMLResponse` | Already the project dependency [VERIFIED: uv.lock:50-51; pyproject.toml `fastapi>=0.165.2`] |
| `html` (stdlib) | py>=3.11 | `html.escape(s, quote=True)` | No dependency, escapes `& < > " '` [ASSUMED: stdlib behaviour from training knowledge] |

### Supporting (tests)
| Library | Version | Purpose |
|---------|---------|---------|
| httpx2 | 2.18.0 (dev, locked) | Backs `fastapi.testclient.TestClient` [VERIFIED: uv.lock:90-91; used by tests/test_api_meeting.py:11] |
| pytest | >=8 | Runner |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| stdlib string building | jinja2 | Not in `uv.lock`; adds a dependency and touches the human-review path (`pyproject.toml`). Rejected. |

**Installation:** none. **Package Legitimacy Audit:** no new packages; section not applicable.

## Architecture Patterns

### System Architecture Diagram

```
GET /meetings/{meeting_id}
        |
        v
  html route (api.py create_app)
        |  calls
        v
  _load_meeting(index_dir, id) ---- load_index ---> index.json
        |                                              |
   ok: dict {meeting_id,title,utterances[]}      fail: HTTPException
        |                                              |
        v                                      except HTTPException as exc
  web.render_meeting(dict)                      status 404 -> web.render_not_found()
        |                                       status 503 -> web.render_unavailable()
        v                                              |
  HTMLResponse(200)  <------------------------ HTMLResponse(exc.status_code)

GET /api/meetings/{id} -> same _load_meeting -> return dict / HTTPException -> {"detail": ...}
```

### Recommended Project Structure
```
src/mnv/api.py          # + _load_meeting helper (moved code), + one HTML route
src/mnv/web.py          # NEW: render_meeting / render_not_found / render_unavailable (pure, no I/O)
tests/test_web_meeting.py  # NEW
```
Why a new `web.py`: tickets 22 (WEB-001) and 24 (WEB-003) also add HTML to `create_app`. Keeping the rendering functions in their own file means the only shared-file edit is a small hunk in `api.py`. Expect trivial merge conflicts there; resolve by keeping both routes. If a sibling lane already created `web.py`, add functions to it rather than a second module.

### Pattern 1: Shared lookup, helper raises HTTPException
**What:** Move the whole `try/except` + loop body of `api_meeting` (`api.py:169-195`) into a helper, unchanged, returning the dict that is currently returned.
```python
# Sketch only. Moved code, no behaviour change.
def _load_meeting(index_dir: Path, meeting_id: str) -> dict:
    try:
        index = load_index(index_dir)
        ...                       # exactly the current body
                return {"meeting_id": meeting_id, "title": title or meeting_id,
                        "utterances": [_format_utterance(u) for u in utterances]}
    except (SearchError, KeyError, TypeError):
        raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
    raise HTTPException(status_code=404, detail=MEETING_NOT_FOUND)

# in create_app
@app.get("/api/meetings/{meeting_id}")
def api_meeting(meeting_id: str) -> dict:
    return _load_meeting(index_dir, meeting_id)

@app.get("/meetings/{meeting_id}", response_class=HTMLResponse)
def page_meeting(meeting_id: str) -> HTMLResponse:
    try:
        meeting = _load_meeting(index_dir, meeting_id)
    except HTTPException as exc:
        if exc.status_code == 404:
            return HTMLResponse(render_not_found(), status_code=404)
        return HTMLResponse(render_unavailable(), status_code=503)
    return HTMLResponse(render_meeting(meeting))
```
Source for the code being moved: `src/mnv/api.py:167-195` [VERIFIED: read this session]. The helper's `raise ... from None` is inside the `except`; the 404 raise stays outside the `try`, as today.
Keep `-> dict` on the JSON route; do not change `response_model`/return shape.

### Pattern 2: Rendering (`web.py`)
- `render_meeting(meeting: dict) -> str`: `<!doctype html>`, `<html lang="en">`, `<meta charset="utf-8">`, `<title>` and `<h1>` both `escape(meeting["title"])`, then `<ol>` with one `<li data-seconds="{start_seconds}" data-time="{time}">`, containing `<time>{time}</time>`, `<strong>{speaker}</strong>`, `<span>{text}</span>` (speaker and text escaped; `time` is generated by `format_time`, but escape anyway for uniformity). Empty utterance list renders an empty `<ol>` (API-002 returns `[]` for a title-only transcript, `test_api_meeting.py:66-76`).
- Use `utterance["time"]` from the helper output; never call `format_time` again.
- Markup hook for WEB-003: `data-seconds`/`data-time` attributes. Do NOT use `id="t-<seconds>"`: two utterances can share a second, which would produce duplicate ids. If ticket 24 needs ids it can add `id="u<index>"`; out of scope here.
- 404 page: fixed text such as "Meeting not found". Do not echo the requested id (avoids reflecting URL input at all). 503 page: fixed text containing the `INDEX_UNAVAILABLE` constant (import it; do not retype the message). Never put exception text or paths in either page.
- Minimal inline `<style>` is fine (no external assets, no network).

### Anti-Patterns to Avoid
- **`@app.exception_handler(HTTPException)` or `StarletteHTTPException`:** global; would change `/api/*` error bodies (`{"detail": ...}` asserted in `tests/test_api_meeting.py:63,141,171`).
- **Duplicating the lookup in the HTML route:** violates D-01 and risks drift from the API's index validation.
- **f-string interpolation of transcript fields without `escape`:** D-08.
- **Calling the JSON route over HTTP from the HTML route:** needless; call the helper.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTML escaping | custom `replace("<", ...)` chain | `html.escape(s, quote=True)` | Handles `& < > " '` correctly and in the right order |
| `hh:mm:ss` | second formatter | `format_time` via `_format_utterance` output (`time` key) | Single precedent (`src/mnv/search.py:95-99`) |
| Meeting lookup + index validation | second loader | `_load_meeting` | D-01 |
| HTML content-type | manual header | `HTMLResponse` | Sets `text/html; charset=utf-8` |

## Runtime State Inventory

Not a rename/refactor phase: omitted.

## Common Pitfalls

### Pitfall 1: Changing JSON error bodies
**What goes wrong:** a global handler turns `/api/*` 404/503 into HTML. **Avoid:** catch `HTTPException` only inside the HTML route. **Warning sign:** any of `test_api_meeting.py` 404/503 tests fails.

### Pitfall 2: Unescaped transcript text
**What goes wrong:** a transcript line like `[00:00:01] <b>Eve</b>: <script>alert(1)</script>` becomes live markup. **Avoid:** escape title, speaker, text. **Check:** test asserts `<script>` absent and `&lt;script&gt;` present.

### Pitfall 3: Moving the 404 raise inside the `try`
`except (SearchError, KeyError, TypeError)` does not catch `HTTPException`, so it would still work, but keep the structure identical to the current code to keep the diff a pure move.

### Pitfall 4: Ids that never reach the route
`{meeting_id}` does not match `/`, so `/meetings/a/b` gets Starlette's default JSON `{"detail":"Not Found"}` 404, not the HTML page [ASSUMED: Starlette path-param default regex `[^/]+`]. Acceptable: ids are file names without `/`. Do not add a `{meeting_id:path}` converter; out of scope. An id like `2026-11-03-weekly-sync.txt` reaches the route and gives the HTML 404 (same as the API test at `test_api_meeting.py:58`).

### Pitfall 5: Rendering twice-escaped or duplicated title
Use the `title` already computed by the helper (`title or meeting_id`); do not reapply the fallback.

### Pitfall 6: Lone surrogates in text
The API-001 code guards lone surrogates (`_SURROGATE_RE`, `api.py:26`) because they cannot be encoded as UTF-8. `ingest` reads transcripts as text and the saved index is JSON, so a lone surrogate could only come from a hand-edited `index.json`. If one is present, `HTMLResponse` encoding raises a 500. The JSON route has the same exposure only through `json.dumps`-style rendering, which escapes surrogates safely, so this is a small new difference. Decide in planning (Open Question 1); do not widen scope silently.

## Code Examples

### Test skeleton (`tests/test_web_meeting.py`)
```python
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import INDEX_UNAVAILABLE, create_app
from mnv.index import index_folder
from mnv.ingest import read_transcript

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

@pytest.fixture
def client(tmp_path):
    index_folder(DATA_DIR, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))

def test_meeting_page_shows_title_and_every_utterance_in_order(client):
    response = client.get("/meetings/2026-11-10-product-review")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert "Product review — 2026-11-10" in html          # title from the data file line 1
    expected = read_transcript(DATA_DIR / "2026-11-10-product-review.txt").utterances
    positions = []
    for u in expected:   # sample has 9 utterances; do not hard-code, but assert len(expected) == 9
        hh, rest = divmod(u.start_seconds, 3600)
        stamp = f"{hh:02d}:{rest // 60:02d}:{rest % 60:02d}"
        ...  # find speaker, stamp, escape(text) after the previous position; positions strictly increase
```
Prefer asserting order by locating each utterance's `data-seconds` marker, or by `html.index(escape(u.text))` strictly increasing. Escape the expected text with `html.escape` in the test (sample text contains `:`; may include apostrophes, e.g. "Let's", which `escape(quote=True)` turns into `&#x27;`). Assert on the escaped form, not the raw text.

Other tests:
- `test_unknown_meeting_returns_html_404` (parametrize `no-such-meeting`, `2026-11-03-weekly-sync.txt`): status 404, content-type starts with `text/html`, body not parseable as the JSON `{"detail": ...}` (assert `"meeting not found"` is not required; assert `"<html"` in body).
- `test_url_encoded_script_id_is_not_echoed`: `client.get("/meetings/%3Cscript%3Ex%3C%2Fscript%3E")` returns 404 and `"<script>" not in response.text`.
- `test_transcript_text_is_escaped`: write `[00:00:01] <b>Eve</b>: <script>alert(1)</script> & more` and title `# <i>T</i>`, index into `tmp_path`, assert `<script>` and `<b>` absent, `&lt;script&gt;` and `&amp;` present, title escaped in both `<title>` and `<h1>`.
- `test_title_falls_back_to_meeting_id` (use the same untitled-file setup as `test_api_meeting.py:80-90`).
- `test_utterances_keep_transcript_order_not_time_order` (reuse the `m.txt` case from `test_api_meeting.py:93-118`): 30, 10, 20 appear in that order.
- `test_title_only_meeting_renders_empty_list` (200, no `<li`).
- `test_index_unavailable_returns_html_503`: parametrize a few of the cases from `test_api_meeting.py:121-143` (missing dir, `{not json`). Assert 503, `text/html`, `INDEX_UNAVAILABLE` text present (escaped form, since the message contains `<folder>`: `html.escape(INDEX_UNAVAILABLE)`), `"Errno" not in text`, `str(tmp_path) not in text`.
- `test_api_errors_stay_json`: with an unknown id and with a missing index, `/api/meetings/...` still returns `application/json` and `{"detail": ...}` (guards against a global handler; the existing API tests also guard this, so keep this one small or skip to avoid duplicate proof).

Note: INDEX_UNAVAILABLE ends with `mnv index <folder>`, so the 503 page must escape it (`&lt;folder&gt;`). Import the constant and escape it in `render_unavailable`.

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| Template engine for any HTML | stdlib string building for one small page | no dependency change; fine at this size |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `html.escape(quote=True)` escapes `& < > " '` (apostrophe as `&#x27;`) | Standard Stack / Code Examples | Test expectation strings differ; tests use `html.escape` themselves so low risk |
| A2 | Starlette path params match `[^/]+` so `/meetings/a/b` gives the default JSON 404 | Pitfall 4 | A different 404 body for ids with `/`; out of scope either way |
| A3 | Lone surrogates can only come from a hand-edited `index.json` | Pitfall 6 | A 500 on a damaged index instead of 503 |

## Open Questions

1. **Damaged-index edge: lone surrogate in a title/speaker/text.**
   - Known: the API-001 path rejects them; the API-002 helper does not. `HTMLResponse` would fail to encode.
   - Recommendation: keep the phase strict (D-01: same helper, no new validation). Note it as a follow-up ticket if wanted. Do not extend `_load_meeting`; that would change JSON behaviour.

2. **`include_in_schema` for the HTML route.** Optional. Default (included in `/openapi.json`) is harmless; leave it.

## Environment Availability

All needs are already present: Python 3.12.16 venv created by `uv run`, fastapi/starlette/httpx2 per `uv.lock`. No external service, no network. Step skipped otherwise.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest >=8 with `fastapi.testclient.TestClient` (httpx2 2.18.0) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options] testpaths = ["tests"]` |
| Quick run command | `uv run pytest tests/test_web_meeting.py -q` |
| Full suite command | `uv run pytest -q && uv run ruff check .` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| WEB-002 | Page shows title and every utterance with speaker and `hh:mm:ss`, in transcript order (sample `2026-11-10-product-review`) | integration | `uv run pytest tests/test_web_meeting.py -q -k shows_title` | Wave 0 |
| WEB-002 | Transcript order, not time order | integration | `... -k transcript_order` | Wave 0 |
| WEB-002 / D-04 | Missing title falls back to meeting id | integration | `... -k falls_back` | Wave 0 |
| WEB-002 / D-05 | Unknown id gives HTML 404 | integration | `... -k html_404` | Wave 0 |
| D-07 | Missing/damaged index gives HTML 503, fixed message, no path/Errno | integration | `... -k html_503` | Wave 0 |
| D-08 | `<script>` and other markup escaped in title, speaker, text; id not echoed | integration | `... -k escaped` | Wave 0 |
| D-01 | JSON contract unchanged | existing | `uv run pytest tests/test_api_meeting.py tests/test_api.py -q` | exists, must pass unchanged |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_web_meeting.py tests/test_api_meeting.py -q`
- **Per wave merge:** `uv run pytest -q && uv run ruff check .`
- **Phase gate:** full suite and ruff green before verify

### Wave 0 Gaps
- [ ] `tests/test_web_meeting.py` covers WEB-002, D-04, D-05, D-07, D-08
- [ ] `src/mnv/web.py` (rendering module) does not exist yet
- Framework install: none needed

## Security Domain

`security_enforcement` is enabled (`.planning/config.json`, ASVS level 1).

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (proposal non-goal: no login) | — |
| V3 Session Management | no | — |
| V4 Access Control | no (read-only local tool) | — |
| V5 Input Validation / output encoding | yes | `html.escape` on all transcript-derived and URL-derived text; do not echo the id |
| V6 Cryptography | no | — |
| V7 Error handling | yes | fixed 503 message, no exception text or paths |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Stored XSS via transcript title/speaker/text | Tampering / Info disclosure | `html.escape(..., quote=True)` on every interpolated field |
| Reflected XSS via the `<id>` in the URL | Tampering | fixed 404 text, id never echoed (or escaped if echoed) |
| Leaking filesystem path or OS error in 503 page | Information disclosure | fixed `INDEX_UNAVAILABLE`; helper never forwards exception text |

## Sources

### Primary (HIGH confidence)
- `src/mnv/api.py` (read in full this session), `src/mnv/search.py:95-99` (`format_time`), `tests/test_api_meeting.py` (read in full), `pyproject.toml`, `uv.lock` (grep of package names), `data/2026-11-10-product-review.txt` (title line and 9 utterance lines), `openspec/changes/add-web-ui/specs/web/spec.md` and `api/spec.md`, `.planning/config.json`.
- Run check: `HTMLResponse.media_type == "text/html"` in the project venv.

### Tertiary (LOW confidence)
- Stdlib `html.escape` and Starlette path matching: training knowledge, tagged `[ASSUMED]` above.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH (lockfile checked; no new dependency)
- Architecture: HIGH (the code to move was read in full)
- Pitfalls: MEDIUM-HIGH (surrogate edge case is untested)

**Research date:** 2026-12-06
**Valid until:** 30 days (stable)
