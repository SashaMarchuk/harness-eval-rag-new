# Phase 14: Search page (ticket 22, WEB-001) - Context

**Gathered:** 2026-12-06
**Status:** Ready for planning. The 3 open points were answered by a person (ticket 22 comment 6, SashaMarchuk).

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
- **D-03:** A query with no matches shows a clear message. Source: WEB-001 and ticket 22 assumption 5. The page text is `No matches found.` (D-13); the CLI keeps `NO_MATCH_MESSAGE` (SRCH-001).

### Values shown
- **D-04:** Time is shown as `hh:mm:ss` from `format_time`. Source: SRCH-001 (citation time as `hh:mm:ss`), API-001 (`hh:mm:ss` time), `src/mnv/search.py`. No timezone conversion (assumption 4).
- **D-05:** Speaker is `speakers[0]` of the chunk; the snippet comes from `make_snippet` (160 characters); results are ranked by the existing BM25 `search()`. Source: SRCH-001 and the Phase 10 decision in `.planning/STATE.md`.
- **D-06:** Result count: 5, the existing default (`MAX_RESULTS`). Ticket 20 (API-001) keeps 5 as the default `k` (ticket 20 comment 6, answer 2). WEB-001 asks for no other count.
- **D-07:** The scenario to satisfy: typing `status page` lists a result from `2026-11-17-incident-retro` with speaker and time. Source: WEB-001; `data/2026-11-17-incident-retro.vtt` lines 16 and 19 contain "status page".

### Stack and safety
- **D-08:** The page is served by the FastAPI app of milestone v2.0. Source: `openspec/changes/add-web-ui/proposal.md` ("A small FastAPI app"), `.planning/PROJECT.md`. Plain HTML with light or no JavaScript (ticket 22 assumption 7).
- **D-09:** All transcript-derived text (title, speaker, snippet) is HTML-escaped. Transcript files are untrusted input. Quality rule, not a product choice.

### Settled by a person (ticket 22 comment 6, SashaMarchuk)
- **D-10 (was OPEN-1): The page lives in the existing FastAPI app and reuses its search code.** Ticket 20 (API-001) is merged to main and is on this branch: `src/mnv/api.py` `create_app`, `fastapi` in `pyproject.toml`. Add `GET /` to that app; reuse `load_index`, `_index_titles`, `search()` and `result_fields` (title falls back to the meeting id). No second app and no mocked API. Source: ticket 22 comment 6 answer 1; `src/mnv/api.py`; `.planning/STATE.md` Phase 13 decisions.
- **D-11 (was OPEN-2): Missing or damaged index → HTTP 503 with the short "run `mnv index`" message, the same as the API.** Use the fixed `INDEX_UNAVAILABLE` text from `src/mnv/api.py`; never show the exception text (it can hold the path or the OS error). Catch the same exception set as `/api/search`. Source: ticket 22 comment 6 answer 2; API-001 behaviour in `src/mnv/api.py`.
- **D-12 (was OPEN-3): Empty or blank query → the plain page with the search box and no message, HTTP 200.** Same as opening `/` with no `q`. Source: ticket 22 comment 6 answer 3.
- **D-13: No match → the page shows exactly `No matches found.`** This replaces the D-03 precedent (the CLI text stays `no matches found`; the page text is new). Source: ticket 22 comment 6 answer 3; WEB-001 ("a clear message when nothing matches").
- **D-14: Result fields confirmed: meeting title, speaker, time (`hh:mm:ss`) and snippet.** Confirms D-02 and D-04. Source: ticket 22 comment 6; WEB-001.
- **D-15: Results are not links.** Linking to the meeting view is WEB-003 (ticket 24), out of scope. Source: ticket 22 comment 6; `openspec/changes/add-web-ui/specs/web/spec.md`.
- **D-16: The PR needs a screenshot of the page.** Source: PRC-001 (`openspec/changes/add-web-ui/specs/contributing/spec.md`); ticket 22 comment 6.

### Claude's Discretion
- Server-side rendering with a form `GET /?q=` versus light JavaScript calling `/api/search` in the same app (assumption 7 allows either; D-10 requires the same app and search code).
- Markup and minimal styling (brief: "styling beyond simple" is out of scope).
- Test client and test layout, following the existing tests over `data/`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements (OpenSpec)
- `openspec/changes/add-web-ui/proposal.md`: why the page and API exist; non-goals.
- `openspec/changes/add-web-ui/specs/web/spec.md`: WEB-001 (this phase). WEB-002 and WEB-003 are out of scope.
- `openspec/changes/add-web-ui/specs/api/spec.md`: API-001, the search endpoint the page builds on (ticket 20, merged).
- `openspec/changes/add-web-ui/specs/contributing/spec.md`: PRC-001, screenshot in the UI pull request.
- `openspec/specs/search/spec.md`: SRCH-001, citation fields and the no-match rule.
- `openspec/specs/index/spec.md`: IDX-001, the saved index.
- `openspec/specs/ingest/spec.md`: ING-001 (title only for `.txt`), ING-002 (`.vtt`, no title).

(The change has no `design.md`.)

### Planning
- `.planning/REQUIREMENTS.md`: WEB-001 entry.
- `.planning/STATE.md`: Phase 10 search decisions.
- `.planning/phases/13-search-api-ticket-20-api-001/13-CONTEXT.md`: app, title and index-error decisions for API-001 (merged).

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/api.py`: `create_app`, `result_fields`, `_index_titles`, `INDEX_UNAVAILABLE`, `DEFAULT_K` (5). The page route goes here.
- `src/mnv/search.py`: `load_index`, `search`, `Hit`, `format_time`, `make_snippet`, `SearchError`, `NO_MATCH_MESSAGE`, `MAX_RESULTS`.
- `src/mnv/index.py`: `DEFAULT_INDEX_DIR` (`index/`), `INDEX_FILE`, `build_index` (FORMAT_VERSION 2 stores the title per meeting).
- `src/mnv/ingest.py`: `Transcript.title` (set for `.txt`, `None` for `.vtt`, line 97).

### Established Patterns
- User-facing failures are typed exceptions with clear messages (`SearchError`).
- Tests use the sample transcripts in `data/`.

### Integration Points
- `pyproject.toml`: `fastapi` is a dependency (ticket 20). Tests use the existing API test client.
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
