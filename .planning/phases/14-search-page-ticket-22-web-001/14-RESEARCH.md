# Phase 14: Search page (ticket 22, WEB-001) - Research

**Researched:** 2026-12-06
**Domain:** One server-rendered HTML route added to the existing FastAPI app (Python 3.11+, uv)
**Confidence:** HIGH (design and test inputs were run in scratch scripts outside the repo)

## User Constraints (from CONTEXT.md)

### Locked Decisions
D-01 to D-16 in `14-CONTEXT.md` are locked. The ones that shape this research:
- **D-08:** Page served by the FastAPI app of milestone v2.0. Plain HTML, light or no JavaScript.
- **D-09:** All transcript-derived text (title, speaker, snippet) is HTML-escaped.
- **D-10:** Page lives in the existing app (`create_app`); reuse `load_index`, `_index_titles`, `search()` and `result_fields`. No second app, no mocked API.
- **D-11:** Missing or damaged index gives HTTP 503 with the fixed `INDEX_UNAVAILABLE` text; never show exception text; catch the same exception set as `/api/search`.
- **D-12:** Empty or blank query gives the plain page with the search box and no message, HTTP 200 (same as `/` with no `q`).
- **D-13:** No match shows exactly `No matches found.`
- **D-14:** Result fields: meeting title, speaker, time (`hh:mm:ss`), snippet.
- **D-15:** Results are not links (WEB-003 is out of scope).
- **D-16:** The PR needs a screenshot of the page (PRC-001).
- D-02..D-07: snippet from `make_snippet` (160 chars), speaker is `speakers[0]`, result count 5, BM25 ranking, scenario `status page` finds `2026-11-17-incident-retro`.

### Claude's Discretion
- Server-side rendering with a form `GET /?q=` versus light JavaScript calling `/api/search`.
- Markup and minimal styling.
- Test client and test layout, following the existing tests over `data/`.

### Deferred Ideas (OUT OF SCOPE)
None. WEB-002 (meeting view), WEB-003 (links to the meeting), API-002 are out of scope.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| WEB-001 | HTML page at `/` with a search box; submitting shows results with meeting title, speaker, time and snippet, or a clear message when nothing matches. Scenario: `status page` lists a result from the incident retro with speaker and time. | Server-rendered `GET /?q=` route, stdlib `html.escape`, shared search helper (sections below). Scenario confirmed against `data/` (see Code Examples). |
</phase_requirements>

## Summary

Add one route, `GET /`, to `create_app` in `src/mnv/api.py`. It returns an `HTMLResponse` built with stdlib `html.escape` and f-strings. It needs no new dependency. `jinja2` is NOT installed (`uv run python -c "import jinja2"` gives `ModuleNotFoundError`) and adding it would change `pyproject.toml` and `uv.lock` for a one-page template. `HTMLResponse` (from `fastapi.responses`) sets `text/html; charset=utf-8` [VERIFIED: ran it in this session].

Use a plain HTML `<form method="get" action="/">` with a text input named `q`. A GET form needs no JavaScript, works in the test client with a single `client.get("/", params={"q": ...})`, and a result page is a bookmarkable URL. JavaScript calling `/api/search` would need a browser to test and would need its own escaping path (`textContent`), so it is more code and harder to verify. Recommendation: server-rendered form, zero JavaScript.

To reuse the search logic without copying the exception set, extract one helper in `api.py` that runs `load_index` + `_index_titles` + `search` + `result_fields`, and one module constant for the exception tuple. `/api/search` and `/` both call it. API behaviour stays identical, and the existing 239 tests (all green now) guard that.

**Primary recommendation:** `GET /` returns `HTMLResponse`; escape every dynamic value with `html.escape(value, quote=True)`; refactor `api_search` onto a shared `_search_results` helper; add `tests/test_web.py` built on the same `index_folder(DATA_DIR, ...)` + `TestClient` pattern as `tests/test_api.py`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Search form and result HTML | API / Backend (FastAPI route renders the page) | Browser (shows the page, submits the GET form) | Server-rendered; no client logic |
| Ranking, snippet, time format | API / Backend (`search.py`, existing) | n/a | Reused unchanged |
| HTML escaping of transcript text | API / Backend | n/a | Must happen where the HTML is built |
| Index load per request | Database / Storage (`index/index.json`, existing) | API / Backend | Loaded on each request, as `/api/search` does |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| fastapi | 0.165.2 (locked, in `pyproject.toml` `fastapi>=0.165.2`) | App, `HTMLResponse` | Already the app framework [VERIFIED: pyproject.toml:7 `"fastapi>=0.165.2",`; `.venv` has `fastapi-0.165.2.dist-info`] |
| html (stdlib) | Python 3.11+ | `html.escape` | No dependency; escapes `& < > " '` with `quote=True` [CITED: docs.python.org/3/library/html.html] |

### Supporting (tests only, already installed)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx2 | 2.18.0 (dev group) | Backs `fastapi.testclient.TestClient` | All page tests [VERIFIED: pyproject.toml:15 `"httpx2>=2.18.0",`; probe showed `TestClient` MRO `starlette.testclient.TestClient -> httpx2.Client`] |
| pytest | >=8 | Runner | `uv run pytest` |
| ruff | >=0.6 | Lint (line length 100) | `uv run ruff check .` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| f-strings + `html.escape` | jinja2 (autoescape) | New dependency in `pyproject.toml` and `uv.lock` for one page; rejected by "keep it small". Not installed. |
| GET form (SSR) | JS `fetch('/api/search')` | Needs a browser to test; second escaping path; rejected. |

**Installation:** none. No package is added, so no Package Legitimacy Audit is needed. Do not touch `pyproject.toml` or `uv.lock`.

## Architecture Patterns

### System Architecture Diagram

```
Browser GET /  or  GET /?q=status+page
        |
        v
  FastAPI route  index_page(q: str | None)
        |
        +-- q is None or blank (q.strip() == "") --> render page, no message ----> 200 HTML
        |
        +-- q has text --> _search_results(index_dir, q, DEFAULT_K)
                               |  load_index -> _index_titles -> search -> result_fields
                               |
                               +-- raises _INDEX_ERRORS --> render page + INDEX_UNAVAILABLE ----> 503 HTML
                               +-- [] ------------------> render page + "No matches found." ---> 200 HTML
                               +-- [result, ...] -------> render page + result list ----------> 200 HTML
        (every dynamic value passes html.escape before it enters the HTML)
```

### Recommended Project Structure
```
src/mnv/api.py        # + _INDEX_ERRORS, _search_results, render helpers, GET / route
tests/test_web.py     # new: page tests (same fixtures style as tests/test_api.py)
tests/test_api.py     # unchanged; it guards that /api/search behaviour does not change
```
Keep the page in `api.py` (D-10: "The page route goes here"). Do not create a template directory or static files. If `api.py` feels crowded, a small `src/mnv/web.py` with pure render functions (`render_page(q, results, message) -> str`) imported by `api.py` is acceptable, but it is not needed for this size.

### Pattern 1: Shared search helper (no duplicated exception set)
**What:** Move the four-step body of `api_search` into a helper; keep the exception tuple in one constant. Each route keeps its own `try/except` that maps to its own response type.
**Why:** The existing tuple in `src/mnv/api.py:163` is `except (SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError):` [VERIFIED: src/mnv/api.py:163]. The page must catch the same set (D-11).
```python
# Source: refactor of src/mnv/api.py lines 153-165 (read this session)
_INDEX_ERRORS = (SearchError, KeyError, TypeError, ValueError, RecursionError, OverflowError)

def _search_results(index_dir: Path, q: str, limit: int) -> list[dict]:
    index = load_index(index_dir)
    titles = _index_titles(index)
    hits = search(index, q, limit)
    return [result_fields(hit, titles[hit.meeting_id]) for hit in hits]

# in create_app:
@app.get("/api/search")
def api_search(q: str | None = None, k: str | None = None) -> list[dict]:
    if q is None or not q.strip():
        raise HTTPException(status_code=400, detail=BAD_QUERY)
    limit = parse_k(k)
    try:
        return _search_results(index_dir, q, limit)
    except _INDEX_ERRORS:
        raise HTTPException(status_code=503, detail=INDEX_UNAVAILABLE) from None
```
Keep the order `q` check, `k` check, then index (Phase 13 decision; tests `test_bad_q_wins_over_missing_index`, `test_bad_k_wins_over_missing_index`, `test_bad_q_is_checked_before_k` cover it). Do not change `/api/meetings/{id}`, which has its own smaller exception set (`SearchError, KeyError, TypeError`) [VERIFIED: src/mnv/api.py:192]; leave it alone (do only what the ticket asks).

### Pattern 2: The page route
**What:** `GET /` with `q: str | None = None`. Use `str | None`, not `str = ""`, so a missing `q` and `q=` behave the same. Use `index_page` as the function name; do not name the route function `search` (shadows the import).
```python
from html import escape
from fastapi.responses import HTMLResponse

NO_MATCHES = "No matches found."   # D-13, exact text, with the final period

@app.get("/", response_class=HTMLResponse)
def index_page(q: str | None = None) -> HTMLResponse:
    if q is None or not q.strip():
        return HTMLResponse(_render_page(""))            # D-12: 200, no message
    try:
        results = _search_results(index_dir, q, DEFAULT_K)
    except _INDEX_ERRORS:
        return HTMLResponse(_render_page(q, message=INDEX_UNAVAILABLE), status_code=503)
    if not results:
        return HTMLResponse(_render_page(q, message=NO_MATCHES))
    return HTMLResponse(_render_page(q, results=results))
```
Render rules for `_render_page`:
- `<!doctype html>`, `<html lang="en">`, `<meta charset="utf-8">`, a `<title>`, one `<form method="get" action="/">` with `<input type="search" name="q" value="{escape(q, quote=True)}">` and a submit button. Echo `q` exactly as the user typed it (do not strip), escaped with `quote=True` because it sits inside an attribute. For the empty and blank cases pass `""` (blank input, as the plain page).
- Message: `<p>{escape(message)}</p>`. Both fixed texts have no HTML special characters; escape them anyway so the rule has no exceptions.
- Results: `<ol>` with one `<li>` per result containing title, speaker, time and snippet, each wrapped in `escape(...)`. Use `result["title"]` (already falls back to the meeting id), `result["speaker"]`, `result["time"]`, `result["snippet"]`. No `<a>` tags (D-15).
- Give each field a stable class (`class="title"`, `"speaker"`, `"time"`, `"snippet"`) so tests can assert on them without parsing HTML trees.
- Minimal inline `<style>` only; no external CSS/JS, no network (CLAUDE.md rule: no network calls).

### Anti-Patterns to Avoid
- **Building HTML with unescaped f-strings:** every `{...}` of transcript-derived or user text must be inside `escape(...)`. Escape the message too, so the rule has no exceptions.
- **Showing the exception text on 503:** use only `INDEX_UNAVAILABLE` (D-11).
- **Making `q` required (FastAPI 422):** keep `str | None = None`; a bare `/` must be 200.
- **Linking results:** WEB-003, out of scope.
- **Adding `k` to the page:** no ticket asks for it; the page uses `DEFAULT_K` (5, same as `MAX_RESULTS`).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTML escaping | custom `replace("<", "&lt;")` chain | `html.escape(value, quote=True)` | Handles `& < > " '` in the right order |
| Search, ranking, time, snippet | a second copy of the BM25 code or of `/api/search` | `_search_results` (shared helper over `load_index`, `_index_titles`, `search`, `result_fields`) | D-10; one exception set |
| Index validation | new checks | `_index_titles` | Already rejects damaged indexes with `SearchError` |
| Template engine | jinja2 | f-strings | No new dependency for one page |

## Common Pitfalls

### Pitfall 1: Unescaped transcript text (XSS)
**What goes wrong:** A transcript with `<script>` in the title, speaker or text runs in the browser.
**Why:** Titles come from `.txt` line 1, speakers from `[hh:mm:ss] Name:` lines and `<v Name>` tags, snippets from text. Probe result (this session): a `.txt` file with title `<script>alert(1)</script> & "T"` and line `[00:00:01] <b>Ann</b> & Co: zebra <img src=x onerror=alert(1)> "quoted" & more` is indexed unchanged, and `/api/search` returns title `<script>alert(1)</script> & "T"`, speaker `<b>Ann</b> & Co` and snippet `zebra <img src=x onerror=alert(1)> "quoted" & more`.
**How to avoid:** `escape()` on title, speaker, time, snippet, the message and the echoed `q`.
**Warning signs:** The test below fails if any raw `<script` or `<img` reaches the body.

### Pitfall 2: `q` echoed into the attribute without `quote=True`
A query like `"><script>alert(1)</script>` closes the `value="..."` attribute. Use `escape(q, quote=True)` (the default of `html.escape` is already `quote=True`; write it explicitly for readers).

### Pitfall 3: Blank query path hits the index
`/?q=%20` must not read the index, so a missing index with a blank query is still 200 (D-12). Check blank before calling the helper. Test it with a missing index.

### Pitfall 4: Refactor changes API behaviour
The shared helper must keep the order of checks and the same `except` tuple. Run `tests/test_api.py` unchanged. Do not edit or weaken any existing test.

### Pitfall 5: Wrong expectation of the speaker in the scenario
The speaker of the top hit for `status page` is `Priya` at `00:00:04`, not `Anna`: the cited speaker is `speakers[0]` of the chunk (D-05) and the chunk starts at 4 seconds. Assert on what the index returns, not on the line where "status page" appears.

### Pitfall 6: Query that tokenizes to nothing
`q=!!!` is not blank but `tokenize` gives no terms, so `search` returns `[]` and the page shows `No matches found.` (same as the API's `[]`). This is acceptable and needs one test.

## Code Examples

### Confirmed WEB-001 scenario (run this session)
```
index_folder(Path("data"), <tmp>/"index"); GET /api/search?q=status page  ->
[('2026-11-17-incident-retro', 'Priya', '00:00:04'), ('2026-11-10-product-review', 'Lena', '00:00:03')]
```
So the first result is from `2026-11-17-incident-retro`, speaker `Priya`, time `00:00:04`, title falls back to the meeting id (`.vtt` has no title). `data/2026-11-17-incident-retro.vtt` lines 16 and 19 contain "status page" [VERIFIED: sed of the file this session]. The page, which uses the same helper and the same default of 5, shows the same order.

### Test fixtures (follow `tests/test_api.py`)
`tests/test_api.py` builds the index and the client like this [VERIFIED: tests/test_api.py:19-22]:
```python
@pytest.fixture
def client(tmp_path):
    index_folder(DATA_DIR, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))
```
with `from fastapi.testclient import TestClient`, `from mnv.api import INDEX_UNAVAILABLE, create_app`, `from mnv.index import index_folder`, and `DATA_DIR = Path(__file__).resolve().parent.parent / "data"`. The test client is `fastapi.testclient.TestClient` running on httpx2 (STATE.md Phase 13: "test client is httpx2").

### XSS and echo test input (verified to index as-is)
```python
def test_transcript_text_is_escaped(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    (folder / "x.txt").write_text(
        '# <script>alert(1)</script> & "T"\n'
        '[00:00:01] <b>Ann</b> & Co: zebra <img src=x onerror=alert(1)> "quoted" & more\n',
        encoding="utf-8",
    )
    index_folder(folder, tmp_path / "index")
    client = TestClient(create_app(tmp_path / "index"))

    body = client.get("/", params={"q": "zebra"}).text

    assert "<script>alert(1)</script>" not in body
    assert "<b>Ann</b>" not in body
    assert "<img" not in body
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;T&quot;" in body
    assert "&lt;b&gt;Ann&lt;/b&gt; &amp; Co" in body
    assert "zebra &lt;img src=x onerror=alert(1)&gt; &quot;quoted&quot; &amp; more" in body
```
Note: `html.escape(quote=True)` turns `"` into `&quot;` and `'` into `&#x27;`. Write the expected strings from that behaviour [CITED: docs.python.org/3/library/html.html]. The title and snippet are in element text, where `&quot;` is still correct HTML.

Echo test: `client.get("/", params={"q": '"><script>alert(1)</script>'})` (a non-blank `q` reads the index, so use the `data/` client; expect 200) and assert the body contains `value="&quot;&gt;&lt;script&gt;alert(1)&lt;/script&gt;"` and no raw `<script>alert(1)</script>`. Also assert a normal query is echoed: `value="status page"` after `GET /?q=status page`.

## Runtime State Inventory

Not applicable: no rename, refactor of stored data or migration. The index format is unchanged.

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| Template engine for any HTML | stdlib escape for a one-page UI | No dependency; fine at this size, revisit if WEB-002/003 grow the markup |

WEB-002 and WEB-003 (later tickets) will add more pages; a shared render module may then be worth it. Not now.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The 503 page also shows the search box (form + the fixed message), not only the message | Pattern 2 | Cosmetic; D-11 only fixes the status code and the text |
| A2 | A query that tokenizes to nothing (`!!!`) shows `No matches found.` | Pitfall 6 | Low; matches the API's `[]` for the same input; D-12 only names empty or blank queries |
| A3 | `<input type="search">` is acceptable markup for "a search box" | Pattern 2 | None for tests; a `text` input is equally fine |

All other claims were verified by reading files or running code this session.

## Open Questions

None that block planning.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | all commands | yes | 0.13.8 | none needed |
| fastapi, httpx2, pytest, ruff | page and tests | yes (in `.venv`) | fastapi 0.165.2, httpx2 2.18.0 | none needed |
| jinja2 | not needed | no | n/a | f-strings + `html.escape` (chosen) |

Baseline run this session: `uv run pytest -q` gives `239 passed`; `uv run ruff check .` gives `All checks passed!`.

For the D-16 screenshot: run the app (for example `uv run uvicorn --factory mnv.api:create_app` after `mnv index data`, if `uvicorn` is available through the fastapi install) and capture `/?q=status page`. The PR body must contain the screenshot (PRC-001). The planner should list this as a task or as a PR-step note; it is not a code deliverable. Whether `uvicorn` is installed was not checked; the planner's task should check it, and if it is missing, use the browser against the test app another way and do not add a dependency without asking.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (>=8) with `fastapi.testclient.TestClient` on httpx2 2.18.0 |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]` `testpaths = ["tests"]`; `[tool.ruff]` `line-length = 100`) |
| Quick run command | `uv run pytest tests/test_web.py tests/test_api.py -q` |
| Full suite command | `uv run pytest && uv run ruff check .` |

### Phase Requirements to Test Map
| Behaviour | Req / Decision | Test Type | Automated Command | File Exists? |
|-----------|----------------|-----------|-------------------|--------------|
| `GET /` with no `q` returns 200, `text/html`, a form with input `name="q"`, no results, no message | WEB-001, D-12 | integration | `uv run pytest tests/test_web.py -k plain -q` | Wave 0 |
| Blank `q` (`""`, `"   "`) returns the same plain page, 200, even when the index is missing | D-12 | integration | `uv run pytest tests/test_web.py -k blank -q` | Wave 0 |
| Scenario: `q=status page` returns 200; first result is `2026-11-17-incident-retro` (title shown as that id), speaker `Priya`, time `00:00:04`, a snippet | WEB-001 scenario, D-07 | integration | `uv run pytest tests/test_web.py -k scenario -q` | Wave 0 |
| Each result shows title, speaker, time `hh:mm:ss` and snippet (use a `.txt` meeting with a title: `charged twice` gives title `Weekly sync — 2026-11-03`, speaker `Anna`, `00:00:05`) | D-02, D-04, D-14 | integration | `uv run pytest tests/test_web.py -k fields -q` | Wave 0 |
| At most 5 results on the page (use many-meeting data as `many_client` in `tests/test_api.py` does) | D-06 | integration | `uv run pytest tests/test_web.py -k default_five -q` | Wave 0 |
| No match (`q=zzzznomatch`) returns 200 and the body contains exactly `No matches found.` | D-13 | integration | `uv run pytest tests/test_web.py -k no_match -q` | Wave 0 |
| Missing index returns 503, body contains `INDEX_UNAVAILABLE` text, form still present | D-11 | integration | `uv run pytest tests/test_web.py -k unavailable -q` | Wave 0 |
| Damaged index (garbage JSON) returns 503 with no path or OS text in the body | D-11 | integration | `uv run pytest tests/test_web.py -k damaged -q` | Wave 0 |
| Transcript title, speaker and snippet are HTML-escaped | D-09 | integration | `uv run pytest tests/test_web.py -k escaped -q` | Wave 0 |
| `q` echoed into the input and escaped (normal value, and `"><script>` value) | WEB-001, D-09 | integration | `uv run pytest tests/test_web.py -k echo -q` | Wave 0 |
| No `<a ` link in the result page | D-15 | integration | `uv run pytest tests/test_web.py -k no_links -q` | Wave 0 |
| `/api/search` behaviour is unchanged after the helper extraction | D-10 | regression | `uv run pytest tests/test_api.py tests/test_api_meeting.py -q` | exists (unchanged) |
| CLI keeps its behaviour | CLAUDE.md | regression | `uv run pytest tests/test_cli_search.py tests/test_search.py -q` | exists (unchanged) |
| `pyproject.toml` / `uv.lock` unchanged (no new dependency) | CLAUDE.md | shell | `git diff --stat -- pyproject.toml uv.lock` shows nothing | n/a |

For the damaged-index case, a simple input is enough: write `"not json"` to `tmp_path / "index" / INDEX_FILE` (`INDEX_FILE` from `mnv.index`); `load_index` raises `SearchError`. `tests/test_api.py` has a richer `write_damaged_index` helper and `DAMAGES` list; the page needs only one or two cases because it shares the helper and tuple with the API. Copy a small helper into the new test file; do not import across test modules.

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_web.py tests/test_api.py -q && uv run ruff check .`
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** Full suite and ruff green before `/gsd-verify-work`; `git diff --stat -- pyproject.toml uv.lock` empty.

### Wave 0 Gaps
- [ ] `tests/test_web.py`: covers WEB-001 and D-09..D-15 (every row above marked Wave 0)
- No framework or fixture install needed; the `client` fixture is re-declared locally in the new file.

## Security Domain

`security_enforcement` is enabled (config: true; ASVS level 1, block on high).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | The milestone has no accounts (proposal non-goals) |
| V3 Session Management | no | No sessions or cookies |
| V4 Access Control | no | Local single-user tool; no roles |
| V5 Input Validation / Output Encoding | yes | `html.escape` on every dynamic value; `q` handled as text only; 503 shows a fixed message |
| V6 Cryptography | no | None |

### Known Threat Patterns for server-rendered HTML over untrusted transcripts

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Stored XSS via transcript title, speaker or text | Tampering / Elevation | `html.escape(quote=True)` on all of them (D-09); XSS test above |
| Reflected XSS via `q` echoed into the input | Tampering | `html.escape(q, quote=True)` in the attribute; echo test |
| Information disclosure through error text (path, OS error) | Information disclosure | Only the fixed `INDEX_UNAVAILABLE`; never `str(exc)` (D-11) |
| Denial of service by a huge `q` | DoS | Not addressed by the ticket; same as `/api/search`. Out of scope. |

## Sources

### Primary (HIGH confidence)
- `src/mnv/api.py`, `src/mnv/search.py`, `pyproject.toml`, `tests/test_api.py`, `data/2026-11-17-incident-retro.vtt` (read this session)
- `openspec/changes/add-web-ui/specs/web/spec.md`, `.../contributing/spec.md`, `.../proposal.md` (read this session)
- Scratch scripts run this session (in the session scratchpad, not in the repo): the `status page` query result, `HTMLResponse` content type, and the XSS fixture indexing

### Secondary (MEDIUM confidence)
- [CITED: docs.python.org/3/library/html.html] `html.escape(s, quote=True)` escapes `& < > " '`; from training knowledge of the stdlib, not re-fetched this session

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, nothing new is installed; the installed set was checked
- Architecture: HIGH, one route over code that exists and is tested
- Pitfalls: HIGH, the XSS and scenario results were run

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (30 days; stable stack)
