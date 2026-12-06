# Phase 14: Search page (ticket 22, WEB-001) - Context

**Gathered:** 2026-12-06
**Status:** Blocked: 3 open questions need a person before planning (see "Open — needs a person")

<domain>
## Phase Boundary

An HTML page at `/` with a search box that shows search results. Requirement: WEB-001 (`openspec/changes/add-web-ui/specs/web/spec.md`). The full requirement text is in the spec; read it there.

Out of scope: WEB-002 (meeting view page), WEB-003 (result links to the meeting at the cited time), API-002 (meeting endpoint). Source: ticket 22 working brief ("Out of scope: other pages") and the openspec web spec.

</domain>

<decisions>
## Implementation Decisions

Each decision names its source. `[auto]` marks a point that GSD `--auto` mode would settle by its recommended option. The harness grill rules override that: a point that changes what the user gets and that no source settles is left open for a person.

### Requirement status and result fields
- **D-01:** WEB-001 is a requirement, not only an external reference ID. Ticket 22 assumption 6 says the opposite; the spec wins. Source: `.planning/REQUIREMENTS.md`, `openspec/changes/add-web-ui/specs/web/spec.md`, CLAUDE.md (requirement text lives only in `openspec/`).
- **D-02:** Each result shows meeting title, speaker, time and snippet. The ticket names only meeting, speaker and time; WEB-001 also requires the snippet. Source: WEB-001.
- **D-03:** A query with no matches shows a clear message. Source: WEB-001 and ticket 22 assumption 5. The CLI wording `no matches found` (`NO_MATCH_MESSAGE`, `src/mnv/search.py`) is the precedent for the text (SRCH-001).

### Values shown
- **D-04:** Time is shown as `hh:mm:ss` from `format_time`. Source: SRCH-001 (citation time as `hh:mm:ss`), API-001 (`hh:mm:ss` time), `src/mnv/search.py`. No timezone conversion (assumption 4).
- **D-05:** Speaker is `speakers[0]` of the chunk; the snippet comes from `make_snippet` (160 characters); results are ranked by the existing BM25 `search()`. Source: SRCH-001 and the Phase 10 decision in `.planning/STATE.md`.
- **D-06:** Result count: 5, the existing default (`MAX_RESULTS`). Ticket 20 (API-001) keeps 5 as the default `k` (ticket 20 comment 6, answer 2). WEB-001 asks for no other count.
- **D-07:** The scenario to satisfy: typing `status page` lists a result from `2026-11-17-incident-retro` with speaker and time. Source: WEB-001; `data/2026-11-17-incident-retro.vtt` lines 16 and 19 contain "status page".

### Stack and safety
- **D-08:** The page is served by the FastAPI app of milestone v2.0. Source: `openspec/changes/add-web-ui/proposal.md` ("A small FastAPI app"), `.planning/PROJECT.md`. Plain HTML with light or no JavaScript (ticket 22 assumption 7).
- **D-09:** All transcript-derived text (title, speaker, snippet) is HTML-escaped. Transcript files are untrusted input. Quality rule, not a product choice.

### Open — needs a person (not settled by any source)
- **OPEN-1: Where the page gets its results, and who creates the web app.** On this branch there is no web app: `pyproject.toml` has `dependencies = []` and there is no FastAPI module. The saved index also stores no meeting title (`build_index` in `src/mnv/index.py`). The ticket brief says "uses the existing meeting data or search source; no new backend or indexing", but no search endpoint exists yet. API-001 (`GET /api/search`) is ticket 20, phase 13, on branch `harness/20261206-021755-f575db/t20`. It is planned there but not merged, and it creates the app and adds the title to the index (13-CONTEXT D-08 on that branch). No harness or project document says whether one ticket may wait for another. Readings:
  - (a) Ticket 22 waits until ticket 20 is merged, then adds the page to ticket 20's app and uses its search code and title data. This matches "no new backend or indexing".
  - (b) Ticket 22 creates its own FastAPI app now and renders results on the server with `load_index` and `search()`. This adds a backend against the brief, and both tickets then create an app and must be merged by hand.
  - (c) Ticket 22 builds only a static page that calls `/api/search` with JavaScript, and its tests mock the endpoint until ticket 20 lands.
  `[auto]` would pick (a). Not adopted: it decides the ticket order, which a person owns.
  If (a) is chosen, two points follow from ticket 20 without a new answer: the title of a meeting with none is its meeting id (ticket 20 comment 6, answer 1; 13-CONTEXT D-09 on t20), and the app starts without a readable index (comment 6, answer 3). Under (b) or (c) the title question from classification (Q2) is open again: show the meeting id, show no title line, or show only the meeting id for every result.
- **OPEN-2: What the page shows when the index is missing or damaged.** `load_index` raises `SearchError`. WEB-001 is silent. Ticket 20's answer covers only `/api/search` (HTTP 503 with a short message to run `mnv index`, no transcript text). Readings:
  - (a) The page shows the same short message ("run `mnv index`") in place of results, with HTTP 503.
  - (b) The same message with HTTP 200, so the page renders as a normal page.
  - (c) A generic "search is not available" message, without naming the command.
  `[auto]` would pick (a). Not adopted: it changes what the user sees, and ticket 20's matching point went to a person.
- **OPEN-3: Submitting an empty or blank query.** API-001 returns HTTP 400 for an empty `q`; WEB-001 says nothing for the page. Readings:
  - (a) Show the plain search page again, with no results and no message (the same as opening `/`).
  - (b) Show a short "enter a query" message.
  - (c) Block the submit in the browser with the `required` attribute, and on the server behave as (a).
  `[auto]` would pick (c). Not adopted: it changes what the user sees.

### Claude's Discretion
- Server-side rendering with a form `GET /?q=` versus light JavaScript, within the reading chosen for OPEN-1 (assumption 7 allows either).
- Markup and minimal styling (brief: "styling beyond simple" is out of scope).
- Test client and test layout, following the existing tests over `data/`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements (OpenSpec)
- `openspec/changes/add-web-ui/proposal.md`: why the page and API exist; non-goals.
- `openspec/changes/add-web-ui/specs/web/spec.md`: WEB-001 (this phase). WEB-002 and WEB-003 are out of scope.
- `openspec/changes/add-web-ui/specs/api/spec.md`: API-001, the search endpoint the page may build on (ticket 20).
- `openspec/specs/search/spec.md`: SRCH-001, citation fields and the no-match rule.
- `openspec/specs/index/spec.md`: IDX-001, the saved index.
- `openspec/specs/ingest/spec.md`: ING-001 (title only for `.txt`), ING-002 (`.vtt`, no title).

(The change has no `design.md`.)

### Planning
- `.planning/REQUIREMENTS.md`: WEB-001 entry.
- `.planning/STATE.md`: Phase 10 search decisions.
- Ticket 20, phase 13 context on branch `harness/20261206-021755-f575db/t20` (`.planning/phases/13-search-api-ticket-20-api-001/13-CONTEXT.md`, commit b6aa73b): app, title and index-error decisions for API-001.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/search.py`: `load_index`, `search`, `Hit`, `format_time`, `make_snippet`, `SearchError`, `NO_MATCH_MESSAGE`, `MAX_RESULTS`.
- `src/mnv/index.py`: `DEFAULT_INDEX_DIR` (`index/`), `INDEX_FILE`, `build_index` (no title per meeting today).
- `src/mnv/ingest.py`: `Transcript.title` (set for `.txt`, `None` for `.vtt`, line 97).

### Established Patterns
- User-facing failures are typed exceptions with clear messages (`SearchError`).
- Tests use the sample transcripts in `data/`.

### Integration Points
- `pyproject.toml`: `dependencies = []`; FastAPI is not added yet on this branch.
- The CLI (`src/mnv/cli.py`) must keep its behaviour.

</code_context>

<specifics>
## Specific Ideas

The WEB-001 scenario: a user types `status page` and submits; the page lists a result from the incident retro (`2026-11-17-incident-retro`) with speaker and time.

</specifics>

<deferred>
## Deferred Ideas

None. The discussion stayed within the phase scope.

</deferred>

---

*Phase: 14-search-page-ticket-22-web-001*
*Context gathered: 2026-12-06*
