# Phase 15: Results open the meeting at the cited time (WEB-003) - Research

**Researched:** 2026-12-06
**Domain:** Server-rendered HTML links and URL fragments in an existing FastAPI app (stdlib only)
**Confidence:** HIGH (code and data read this session); browser scroll behaviour is MEDIUM (spec knowledge, see A1)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** WEB-003 is a real requirement in OpenSpec, not only a tracking ID. Source: `openspec/changes/add-web-ui/specs/web/spec.md`, `.planning/REQUIREMENTS.md`, CLAUDE.md.
- **D-02:** The cited utterance is the first non-blank utterance of the result's chunk. Its start equals the result's `start_seconds`.
- **D-03:** The link names the cited utterance by its start time in seconds, not by an utterance index. Exact URL form (fragment or query parameter) is Claude's discretion. Reversibility: costly (the link form becomes a URL contract between the search page and the meeting view).
- **D-04:** The page to open is `/meetings/<id>`. Source: WEB-002.
- **D-05:** If several utterances of one meeting share the cited start second, the first of them in transcript order is the target.
- **D-06:** Any clearly visible highlight on the target utterance is acceptable.
- **D-07:** No browser test framework is added. Tests check the result link and the meeting HTML (target element id or marker, highlight class or rule) with the FastAPI test client.
- **D-08:** Build on the merged pages; add only WEB-003. Do not rebuild either page.
- **D-09:** An anchor per utterance is allowed; keyed by the utterance start in seconds. The meeting page already writes `data-seconds` on each `li.utterance`.
- **D-10:** The PR needs a short video or screenshots that show the highlighted line in view (PRC-001).

### Claude's Discretion
- URL form for the time (D-03), element ids, and whether scroll and highlight use a URL fragment with CSS `:target`, server-side marking, or a small script, as long as D-07 tests can prove the target and highlight.

### Deferred Ideas (OUT OF SCOPE)
- Cross-chunk same-second collision (cue at 61.2 s ends one chunk, cue at 61.8 s starts the next, both start 61): with D-05 the link lands on the earlier cue. Fix needs an utterance index in API-001 results, out of scope. New ticket if it matters.
- Out of scope (brief): search ranking, result content, unrelated meeting page changes.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| WEB-003 | Each result on the search page links to the meeting view at the cited utterance; the meeting view scrolls to that utterance and highlights it. Full text and scenario (`00:01:02` of the weekly sync): `openspec/changes/add-web-ui/specs/web/spec.md` lines 17-22. Executors read it before planning. | Fragment link `/meetings/<quoted id>#t-<seconds>` + `id="t-<seconds>"` on the first utterance of that second + CSS `:target` rule. Tests in `tests/test_web.py` and `tests/test_web_meeting.py`. |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Small and deterministic: no API keys, no network calls, no embeddings. No new dependency.
- Every change comes with tests. Never skip or weaken a test (see Pitfall 1: one existing test must be replaced because WEB-003 reverses its premise).
- Do only what the ticket asks; extra ideas go in a new ticket.
- PRs and code comments in English.
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .` (line length 100).
- Requirement text only in `openspec/`; GSD never edits `openspec/`. List `proposal.md` and the delta specs in `<canonical_refs>`; no `design.md` exists.
- Implement only through GSD. No project skills directory found.

## Summary

Use a URL fragment. The search result links to `/meetings/<id>#t-<seconds>`. Each `li.utterance` on the meeting page gets `id="t-<seconds>"` (first utterance of each second only, D-05). One CSS rule `li.utterance:target` highlights it. Browsers scroll to the fragment target on load by themselves. No JavaScript, no new dependency, no server change to the route, and the meeting JSON API is untouched. [CITED: developer.mozilla.org/en-US/docs/Web/CSS/:target says the target element is derived from the URL fragment at document load; the scroll-into-view behaviour is HTML-spec fragment navigation, see A1]

The fragment is never sent to the server. So `TestClient` tests prove the three server-side facts that make the browser behaviour follow: the result `href` value, the `id` on the right element, and the `:target` rule in the page CSS. The browser behaviour itself is covered by a manual check that produces the PR screenshot (D-10).

All values were checked against the data and code. Whole-second `int` starts hold everywhere: every `start_seconds` in the sample data is an `int`, and `_format_utterance` rejects a non-int start with `SearchError` (`src/mnv/api.py:209-210`). Meeting ids are file stems and can hold spaces, `#`, `%` and `?`, so the href needs `urllib.parse.quote(id, safe="")` as well as HTML escaping. I proved with a probe that an unquoted `#` breaks the route and the quoted form works.

**Primary recommendation:** add two pure helpers `utterance_anchor(seconds)` and `meeting_href(meeting_id, seconds)` to `src/mnv/web.py`; use `meeting_href` in `_render_result` (api.py) around the title text; give the first utterance of each second `id` in `render_meeting`; add a `:target` + `scroll-margin-top` rule to `_STYLE`; replace `test_results_have_no_links`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Build the result link (href) | Frontend Server (SSR, `api.py` `_render_result` + `web.py` helper) | Browser (follows link) | The server knows meeting id and start second; no client code. |
| Name the target element (id, first of a second) | Frontend Server (`web.py` `render_meeting`) | — | Dedupe needs the whole utterance list, which only the renderer has. |
| Scroll to the target | Browser (native fragment navigation) | — | No JS; the browser scrolls to the element whose id equals the fragment. |
| Highlight the target | Browser (CSS `:target`) | Frontend Server (ships the rule in `_STYLE`) | Pure CSS, deterministic. |
| Meeting lookup, 404/503 | API / Backend (`_load_meeting`) | — | Unchanged. |

## Standard Stack

No new packages. `pyproject.toml` and `uv.lock` stay untouched. **Package Legitimacy Audit:** no external packages installed; not applicable.

### Core
| Library | Version | Purpose | Why |
|---------|---------|---------|-----|
| `html.escape` (stdlib) | py>=3.11 | Escape text and attribute values | Already used in `api.py:10` and `web.py:7` |
| `urllib.parse.quote` (stdlib) | py>=3.11 | Percent-encode the meeting id in the href path | Only stdlib way; `quote(s, safe="")` also encodes `/`. Output checked this session: `quote("a b/ü#?%", safe="")` gave `a%20b%2F%C3%BC%23%3F%25` [VERIFIED: ran in this session] |
| fastapi `HTMLResponse` + `fastapi.testclient.TestClient` | locked (fastapi 0.165.2, httpx2 2.18.0 dev) | Pages and tests | Existing project stack, per prior phase research (17-RESEARCH.md) |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Fragment `#t-62` + `:target` | Query param `?t=62` + server marks the `li` with a class, plus a tiny `scrollIntoView` script | Needs JS for scroll (cannot be tested under D-07), a second URL form to keep stable, and the route must read the param. More code, same result. Rejected. |
| Fragment + `:target` | JS `location.hash` highlight script | Not testable without a browser (D-07). Rejected. |
| `id` only on the first same-second utterance | Suffix ids `t-62-2` for the rest | D-05 says the first is the target; extra ids add nothing a link can reach. Rejected: no id for the others. |

## Architecture Patterns

### System Architecture Diagram

```
GET /?q=...  -> _search_results -> result_fields (meeting_id, start_seconds int, ...)
                                        |
                        _render_result: href = meeting_href(meeting_id, start_seconds)
                                        |   "/meetings/" + quote(id, safe="") + "#t-" + str(int)
                                        v
                      HTML  <a href="/meetings/<q-id>#t-62">title</a>
                                        |
                          user clicks (browser)
                                        v
GET /meetings/<q-id>   (fragment stays in the browser, never sent)
        -> meeting_page -> _load_meeting -> render_meeting
              for each utterance in order:
                 first time this second is seen -> <li id="t-62" class="utterance" data-seconds="62">
                 repeat second                  -> <li class="utterance" data-seconds="62">   (no id)
        v
Browser loads page, URL fragment "t-62" = target element
        -> scrolls it into view (scroll-margin-top keeps it clear of the edge)
        -> li.utterance:target { highlight } applies
```

### Recommended change set (minimal diff)
```
src/mnv/web.py   # + utterance_anchor(), meeting_href(); id in render_meeting; :target rule in _STYLE
src/mnv/api.py   # _render_result: link the title; fix docstring; import meeting_href
tests/test_web.py          # replace test_results_have_no_links; add link tests
tests/test_web_meeting.py  # add id / dedupe / :target tests
```
Placement: both helpers live in `web.py` so the `t-` prefix exists in one place. `web.py` "imports nothing from the mnv package" (its docstring); the helpers need only stdlib, so that holds. `api.py` already imports from `mnv.web` (`api.py:19`), so adding `meeting_href` is a one-name import change. The route `meeting_page` and `_load_meeting` need no change. [VERIFIED: src/mnv/api.py:19, src/mnv/web.py:1-7 read this session]

### Pattern 1: The two helpers (web.py)
```python
from urllib.parse import quote

ANCHOR_PREFIX = "t-"

def utterance_anchor(seconds: int) -> str:
    """The element id of the utterance that starts at this whole second."""
    return f"{ANCHOR_PREFIX}{int(seconds)}"

def meeting_href(meeting_id: str, seconds: int) -> str:
    """Link to the meeting page at the utterance that starts at this second."""
    return f"/meetings/{quote(meeting_id, safe='')}#{utterance_anchor(seconds)}"
```
`api.py` then escapes the whole href with `escape(href, quote=True)` when writing the attribute. After `quote`, the path holds only `A-Za-z0-9_.-~` and `%XX`, and the fragment holds `t-` and digits, so escaping is a no-op in practice; keep it as defence in depth and for uniformity with every other value on the page ("Every value in HTML is escaped with `html.escape`", CONTEXT.md).

### Pattern 2: id on the first utterance of each second (web.py `render_meeting`)
The current generator builds each `<li>` in one expression (`web.py:44-51`). Replace it with a loop that keeps `seen: set[int]`:
```python
seen: set[int] = set()
rows = []
for u in meeting["utterances"]:
    seconds = int(u["start_seconds"])
    ident = ""
    if seconds not in seen:
        seen.add(seconds)
        ident = f' id="{utterance_anchor(seconds)}"'
    rows.append(f'<li class="utterance"{ident} data-seconds="{seconds}">...')
```
Keep the inner markup (`span.time`, `span.speaker`, `span.text`) byte-identical so the existing `MeetingPage` parser tests pass unchanged. The test parser reads `class` and `data-seconds` only, so an extra `id` attribute breaks nothing. [VERIFIED: tests/test_web_meeting.py:44-92 read this session]

### Pattern 3: CSS (append to `_STYLE` in web.py)
```css
li.utterance { margin: 0.5rem 0; scroll-margin-top: 1rem; }
li.utterance:target { background: #fff3b0; outline: 2px solid #1a1a1a; outline-offset: 2px; }
```
- Contrast: default text is black-ish on `#fff3b0` (light yellow), far above WCAG AA 4.5:1; the grey `.time` (`#666`) on `#fff3b0` is about 4.9:1 by estimate (A2: estimated, not computed with a tool; the planner may swap to a darker `.time` colour inside `:target` if it wants a margin).
- The `outline` keeps the highlight visible when a user's forced-colors mode drops background colours, so the highlight is not colour-only.
- `scroll-margin-top` stops the target from sitting flush against the viewport top edge after the scroll. It is a harmless no-op in browsers that ignore it.
- Do not add transitions or animation: deterministic, and no motion issue.
- The existing meeting-page test forbids `url(` and `@import` in the response; these rules use neither. [VERIFIED: tests/test_web_meeting.py:371-385]

### Pattern 4: The result link (api.py `_render_result`)
Wrap only the title text in one anchor inside the existing `span.title`:
```python
href = escape(meeting_href(result["meeting_id"], result["start_seconds"]), quote=True)
f'<span class="title"><a href="{href}">{escape(result["title"])}</a></span>'
```
Why this shape: the existing `PageParser` in `tests/test_web.py:21-66` collects field text by `class` on the span and ignores unknown tags, so `results[i]["title"]` still equals the title text, and `test_each_result_shows_title_speaker_time_snippet` (`tests/test_web.py:~120`) passes unchanged. One link per result keeps the "one result = one target" check simple. Change the docstring "every value is escaped, nothing is a link" to say the title links to the meeting at the cited second.

`result["start_seconds"]` is an int for all real data. A float start can sit in a hand-made index, but `format_time` (`search.py:95-99`, `f"{hours:02d}"` on a float) raises `ValueError`, which `_INDEX_ERRORS` catches and turns into the 503 page, so a float never reaches `_render_result`. `int()` in `utterance_anchor` is a cheap guard only. [VERIFIED: src/mnv/api.py:35, 54, 266-269; src/mnv/search.py:95-99]

### Anti-Patterns to Avoid
- **Linking by utterance index:** needs a new field in API-001 results; out of scope (D-03).
- **Putting `id` on every utterance, same ids repeated:** duplicate ids are invalid HTML and the browser picks the first anyway; use one id per second.
- **A script for scroll:** untestable under D-07 and unnecessary.
- **Raising or changing the meeting JSON** (`/api/meetings/<id>`) or `result_fields`: out of scope; `tests/test_api.py` and `tests/test_api_meeting.py` must pass unchanged.
- **Opening the meeting with a query param and server logic:** adds a URL contract that needs validation.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Path encoding of the id | Manual `.replace(" ", "%20")` | `urllib.parse.quote(id, safe="")` | Handles `#`, `?`, `%`, `/`, non-ASCII (UTF-8 percent-encoding) |
| HTML attribute escaping | Manual replace | `html.escape(value, quote=True)` | Already the project pattern |
| Scroll-to-element | A JS `scrollIntoView` call | Native fragment navigation | Zero code, same result |
| Highlight | A class set by script | CSS `:target` | Zero code; provable from the CSS text |
| Browser testing | Selenium/Playwright dependency | Manual screenshot step (D-07, D-10) | Rule: no test framework added |

## Runtime State Inventory

Not a rename/refactor/migration phase. Omitted. (Index format unchanged; no stored data, service config, OS state, secrets or build artifacts are touched.)

## Common Pitfalls

### Pitfall 1: `test_results_have_no_links` now contradicts the requirement
**What goes wrong:** `tests/test_web.py:243-250` asserts `tags["a"] == 0` and `"<a " not in response.text` on both `/` and a results page. It will fail the moment results link. CLAUDE.md says never weaken a test.
**Why it happens:** The test encoded WEB-001 behaviour that WEB-003 explicitly changes.
**How to avoid:** Replace it (do not delete silently) with a stricter test: the plain root page has no `<a>`; a results page has exactly one `<a>` per result and each href equals `meeting_href(...)` for that result. Record in the SUMMARY that the old assertion was reversed by WEB-003 and why the replacement is stronger.
**Warning signs:** Red run of `uv run pytest tests/test_web.py` after the markup change.

### Pitfall 2: Unquoted meeting id breaks the link
**What goes wrong:** An id such as `a b#c%d?e` (a legal file stem) put raw in the path makes `#` start the fragment and `?` start the query; the link opens the wrong place.
**Evidence:** probe this session with a file named `a b#c%d?e.txt`: the quoted href `/meetings/a%20b%23c%25d%3Fe#t-10` returned 200; the unquoted path `/meetings/a b#c%d?e` returned 404 (the fragment and query were cut off). [VERIFIED: ran in this session via TestClient]
**How to avoid:** `quote(id, safe="")`; test with such an id.
**Note:** `%2F` does not route (`/meetings/a%2Fb` gives 404 in the probe), but a file stem cannot contain `/`, so no real id needs it. `safe=""` is still right (keeps the `/` out of the path). [VERIFIED: probe]

### Pitfall 3: Same-second utterances steal or lose the id
**What goes wrong:** If every same-second `li` gets the id, ids repeat; if none does, the link hits nothing.
**How to avoid:** First of each second gets the id (D-05). Test with the existing same-second fixture shape (`tests/test_web_meeting.py:290-309`, three utterances at 10 s): exactly one `id="t-10"`, on the first.
**Data check:** In the sample data every meeting has all-distinct starts (weekly-sync 13 utterances / 13 distinct seconds, product-review 9/9, incident-retro 6/6), all `int` [VERIFIED: probe over the saved `index.json`], so the sample data never exercises the collision; tests must build their own.

### Pitfall 4: The scenario time `00:01:02` is not a chunk start in the sample data
**What goes wrong:** A test that searches the sample data for the `00:01:02` weekly-sync line finds no such result. Chunk starts for weekly-sync are only 5 and 181 seconds (`index.json` chunks, probe). `00:01:02` (62 s) is an utterance start (Marco, `data/2026-11-03-weekly-sync.txt` line 5), but no search result cites it.
**How to avoid:** For the WEB-003 scenario test, build a small folder (as `tests/test_web_meeting.py` does with `write` and `client_for`) where a long first utterance fills a chunk so the next chunk starts at `[00:01:02]`, or build the index directly with `build_index` and `save_index` (as `many_client` does in `tests/test_web.py:~100`). Also keep a real-data test: query `verification link` returns two weekly-sync results (5 s and 181 s) = "results pointing to different lines of the same meeting each land on their own line". [VERIFIED: probe output]

### Pitfall 5: Fragment is invisible to the server and to `TestClient`
**What goes wrong:** `client.get(".../x#t-181")` does not send or assert the fragment; a test that "follows" the link proves only that the page loads.
**How to avoid:** Assert the pieces separately: href string, `id` in the body of the page the href points to, and the CSS rule. A combined link-follow test is still useful: split the href at `#`, GET the path part (status 200), parse the body, assert an element whose `id` equals the fragment exists and is a `li.utterance` with the expected `data-seconds`.

### Pitfall 6: Fragment target vs fixed headers / viewport
The meeting page has no fixed header, so no offset trouble. `scroll-margin-top` is cosmetic. Very short meetings (fit in one screen) never scroll; the highlight still shows. For the PR screenshot use a long meeting (see Manual check).

## Code Examples

### Tests that need no browser
```python
# tests/test_web.py (search page) - sketch
from urllib.parse import quote
from mnv.web import meeting_href

def test_each_result_links_to_its_meeting_at_the_cited_second(client):
    api = client.get("/api/search", params={"q": "verification link"}).json()
    page = parse_page(client.get("/", params={"q": "verification link"}).text)
    assert len(api) == 2 and len({r["start_seconds"] for r in api}) == 2   # same meeting, two lines
    hrefs = [link["href"] for link in page.links]          # PageParser gains a `links` list
    assert hrefs == ["/meetings/2026-11-03-weekly-sync#t-5", "/meetings/2026-11-03-weekly-sync#t-181"]
```
```python
# tests/test_web_meeting.py - follow a link and find its target
def test_link_target_exists_on_the_opened_page(client, ...):
    path, fragment = href.split("#")
    response = client.get(path)
    assert response.status_code == 200
    assert (fragment, ...) in [(attrs["id"], attrs["data-seconds"]) for tag, attrs in page.attrs_by_tag if tag == "li" and "id" in attrs]
```
```python
# CSS rule present (substring test, raw response text)
assert "li.utterance:target" in response.text
assert "scroll-margin-top" in response.text
```
Assert the rule both on the selector and on a visible property (`background`, `outline`), so removing the highlight fails the test. Use `html.escape` helpers as the existing tests do for raw-text checks.

### Edge cases to include
- Several same-second utterances: one `id`, on the first (Pitfall 3).
- Meeting id with space, `#`, `%`, `?`, non-ASCII: href quoted, `&`, `<`, `"` in an id also escaped (look at `test_meeting_id_in_fallback_title_is_escaped`, `tests/test_web_meeting.py:223`, for how such files are made; if the OS refuses a name, record it and use the closest legal name, as the 17 plan did).
- Whole-meeting check: every distinct `data-seconds` value appears as exactly one `id` (`len(ids) == len(set(ids))`).
- Title-only meeting (no utterances): no `id`, page unchanged.
- Existing tests unchanged and green: `tests/test_web_meeting.py` parser cases, `tests/test_api.py`, `tests/test_api_meeting.py`.

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| JS `scrollIntoView` + class toggle for deep links | URL fragment + `:target` + `scroll-margin-top` | No script; works with the page saved as a file; fully server-testable |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Browsers scroll an element with `id` equal to the URL fragment into view on load, and apply `:target` to it. MDN confirms the `:target` matching and the load-time target derivation but does not state the scroll in the text I read. The scroll is standard HTML fragment navigation from training knowledge. | Summary, Architecture | Low. The manual screenshot step (D-10) proves it in a real browser before the PR. If it failed, a 3-line script would be needed (and a new decision). |
| A2 | Contrast of `.time` (`#666`) on `#fff3b0` is about 4.9:1 (estimated by hand). Black on `#fff3b0` is far above 4.5:1. | Pattern 3 | Low. Cosmetic; the planner may darken `.time` inside `:target`. |
| A3 | `scroll-margin-top` is supported by current evergreen browsers and ignored elsewhere. | Pattern 3 | Negligible (cosmetic). |

## Open Questions

1. **Should the link wrap the title or the time?**
   - What we know: either gives one link per result; tests parse the title text from `span.title`, which survives an inner `<a>`.
   - Recommendation: wrap the title (larger click target, link text is meaningful out of context). Not a locked decision, so the planner can fix it without asking.
2. **Replacing `test_results_have_no_links`.**
   - It must change (Pitfall 1). Recommendation: the plan states this explicitly so the executor does not read it as weakening a test.

No question needs the owner.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python / uv / pytest / ruff | tests, lint | yes | `uv run pytest` ran: 283 passed in 1.15 s on this branch | none needed |
| A web server (uvicorn) | PR screenshot only | not locked (`grep uvicorn uv.lock` found nothing) | - | Save TestClient output to a scratch `.html` file and open it as `file://...#t-N` (inline CSS only, so it looks as served) |
| A browser | PR screenshot / video | present on the user's machine (Playwright persistent is available to the orchestrator); not needed by tests | - | none for the screenshot; the step is manual |

Missing with no fallback: none for execution. The screenshot is a later step, not a code dependency.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (>=8) with `fastapi.testclient.TestClient` (httpx2 dev dependency) |
| Config file | `pyproject.toml` (ruff line length 100) |
| Quick run command | `uv run pytest tests/test_web.py tests/test_web_meeting.py -q` |
| Full suite command | `uv run pytest && uv run ruff check .` |
| Baseline | 283 passed before the phase (this session) |

### Acceptance checks -> tests
| Ticket check | Requirement | Test type | Automated command | File |
|--------------|-------------|-----------|-------------------|------|
| Clicking a result opens the page of the meeting it belongs to | WEB-003 | unit (TestClient): href path equals `/meetings/<quoted meeting_id>`; GET of that path is 200 and shows that meeting's title | `uv run pytest tests/test_web.py -q -k link` | extend `tests/test_web.py` |
| On load the matched line is scrolled into view | WEB-003 | unit proves the precondition: the href fragment equals the `id` of the matching `li.utterance` (same `data-seconds` as the result `start_seconds`); `:target`/scroll itself is browser behaviour | `uv run pytest tests/test_web_meeting.py -q -k anchor` | `tests/test_web_meeting.py` |
| The matched line is visibly highlighted | WEB-003 | unit: `li.utterance:target` rule with a `background` and an `outline` is in the page CSS | `uv run pytest tests/test_web_meeting.py -q -k highlight` | `tests/test_web_meeting.py` |
| Different lines of the same meeting each land on their own line | WEB-003 | unit: query `verification link` gives two weekly-sync results with hrefs `#t-5` and `#t-181`; both ids exist, once each | `uv run pytest tests/test_web.py -q -k same_meeting` | `tests/test_web.py` |
| Scenario: result cited at `00:01:02` | WEB-003 | unit: small built index whose chunk starts at 62 s; result href ends `#t-62`; page has `id="t-62"` on the 00:01:02 utterance | `uv run pytest tests/test_web.py -q -k scenario` | `tests/test_web.py` |
| Same-second utterances: first gets the id (D-05) | WEB-003 | unit, fixture like `tests/test_web_meeting.py:290-309` | `-k same_second` | `tests/test_web_meeting.py` |
| Id with `# ? % space` and markup chars is quoted and escaped | WEB-003 / security | unit | `-k quoted` | `tests/test_web.py` |
| Old no-links test replaced | WEB-003 | unit (root has 0 `<a>`; each result exactly 1) | `-k links` | `tests/test_web.py` |
| Meeting JSON/API untouched | regression | existing | `uv run pytest tests/test_api.py tests/test_api_meeting.py -q` | existing, unchanged |
| PR shows the highlighted line in view (PRC-001, D-10) | PRC-001 | **manual**, after execution (no browser framework allowed, D-07) | see below | n/a |

### Manual check that produces the PR screenshot (D-10)
1. In a scratch folder (not the repo), build an index of `data/` plus one generated long meeting (about 60 utterances, so the cited line is below the first screen), using `index_folder` and `TestClient` as the tests do.
2. Take the href from the search page for a result (`GET /?q=...`), e.g. `/meetings/2026-11-03-weekly-sync#t-181`. Save the TestClient body of the meeting page to `scratch/meeting.html`. The page uses only inline CSS and no external resource (checked by `test_meeting_page_loads_nothing_external`), so it looks the same as the served page.
3. Open `file:///.../meeting.html#t-181` in a browser; take a screenshot (and a short video of clicking from the saved search page, if wanted; note the search page's links are root-relative `/meetings/...`, so for a click-through video serve both pages, e.g. with a stdlib `http.server` mapping, or just screenshot the meeting page with the fragment). Confirm the line is highlighted and in view.
4. Attach to the PR description. Leave `pyproject.toml` and `uv.lock` unchanged.

### Sampling Rate
- Per task commit: `uv run pytest tests/test_web.py tests/test_web_meeting.py -q`
- Per wave merge / phase gate: `uv run pytest && uv run ruff check .` green before `/gsd-verify-work`

### Wave 0 Gaps
- None for infrastructure: pytest, TestClient, `MeetingPage` and `PageParser` helpers exist. `PageParser` in `tests/test_web.py` needs a small addition to collect `<a href>` (a `links` list); that is test code inside the phase, not a missing framework.

## Security Domain

`security_enforcement` is on (config absent-key default; `.planning/config.json` has `"security_enforcement": true`, ASVS level 1).

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication / V3 Session | no | No accounts (proposal non-goals) |
| V4 Access Control | no | Public local pages, no auth model |
| V5 Input Validation / output encoding | yes | `html.escape(..., quote=True)` on every attribute and text; `quote(id, safe="")` for the path part; fragment built from an `int` only |
| V6 Cryptography | no | - |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| XSS through a meeting id or title in the href or text | Tampering | Meeting id is a file stem (untrusted). `quote(safe="")` leaves only unreserved characters and `%XX` in the path; then `escape(quote=True)`. A `"` or `<` in an id becomes `%22` / `%3C`. Add a test with `"`, `<`, `&` in an id (if the OS accepts the name). |
| `javascript:` or other scheme injection through href | Tampering | The href always starts with the literal `/meetings/`; the id is never the start of the value, and `quote` removes `:` so no scheme can form. |
| Open redirect / `//host` | Spoofing | Fixed `/meetings/` prefix; `quote` encodes `/` so the id cannot add path segments or a `//` start. No redirect response is involved. |
| Path/fragment injection (`#`, `?` in an id) | Tampering | Encoded to `%23`, `%3F` (Pitfall 2 probe). The fragment is `t-` plus `int`, never user text. |
| Id injection through utterance text | Tampering | `id` values come only from `int(start_seconds)`; no transcript text reaches an attribute except through `escape`. |
| Error pages echoing the id | Information disclosure | Unchanged: 404/503 pages never echo the id (`web.py` `render_not_found`). Do not change. |

## Sources

### Primary (HIGH confidence, read in this session)
- `src/mnv/api.py` (lines 1-290), `src/mnv/web.py` (1-68), `src/mnv/search.py` (95-99), `src/mnv/index.py` (45-90), `src/mnv/chunking.py` (34-70), `src/mnv/ingest.py` (30-120)
- `tests/test_web.py`, `tests/test_web_meeting.py` (read the helpers and the tests cited)
- `openspec/changes/add-web-ui/specs/web/spec.md`, `.../contributing/spec.md`, `.../proposal.md`
- `.planning/phases/17-.../17-RESEARCH.md`
- Probe scripts run against `data/` and a temp index (quote round trip, 404 on unquoted id, per-meeting start-second uniqueness and int type, chunk starts, `verification link` results)

### Secondary (MEDIUM)
- developer.mozilla.org/en-US/docs/Web/CSS/:target (target element derived from the URL fragment at document load; page does not mention scrolling)

### Tertiary (LOW)
- Training knowledge for the browser scroll-to-fragment behaviour and `scroll-margin-top` support (A1, A3)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, no new packages, stdlib only
- Architecture: HIGH, verified against the merged code and probes
- Pitfalls: HIGH, reproduced with probes
- Browser behaviour: MEDIUM, closed by the manual screenshot step

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (30 days; stable, code-local)
