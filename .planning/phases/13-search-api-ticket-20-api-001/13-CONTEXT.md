# Phase 13: Search API (ticket 20, API-001) - Context

**Gathered:** 2026-12-06
**Updated:** 2026-12-06 (grill step: the 3 open points are settled by the ticket owner, ticket 20 comment 6)
**Status:** Ready for planning

<domain>
## Phase Boundary

A small FastAPI app that serves `GET /api/search?q=<query>&k=<n>` and returns search results from the saved BM25 index as JSON. Requirement: API-001 (`openspec/changes/add-web-ui/specs/api/spec.md`). The full requirement text is in the spec; read it there.

Out of scope: API-002 (meeting endpoint), WEB-001..003 (pages), PRC-001. These belong to other tickets (ticket 20 assumption 6).

</domain>

<decisions>
## Implementation Decisions

Each decision names its source. `[auto]` marks a point that GSD `--auto` mode would settle by its recommended option. The harness grill rules override that: a point that changes what the client gets and that no source settles is left open for a person.

### Response shape
- **D-01:** Each result carries the six fields that API-001 names: meeting id, meeting title, speaker, start time in seconds, `hh:mm:ss` time and snippet. The ticket and assumption 4 list only four fields (meeting, speaker, time, snippet). API-001 wins (CLAUDE.md: requirement text lives only in `openspec/`). Source: API-001.
- **D-02:** The response top level is a JSON list of result objects. Source: ticket 20 assumption 4. API-001 says "JSON with a list of results" and does not contradict it.
- **D-03:** A valid query with no matches returns HTTP 200 and an empty list. Source: ticket 20 assumption 5. This matches SRCH-001: no match is not an error (`openspec/specs/search/spec.md`).
- **D-04:** Speaker, time and snippet values reuse the CLI rules: the speaker is `speakers[0]` of the chunk, the time comes from `format_time`, and the snippet comes from `make_snippet` (160 characters). Source: SRCH-001 and the Phase 10 decision in `.planning/STATE.md`.

### Query validation
- **D-05:** A missing, empty or whitespace-only `q` returns HTTP 400. Source: API-001 ("A missing or empty `q` SHALL return HTTP 400") and assumption 2 (whitespace-only counts as empty). FastAPI returns 422 by default for a missing required parameter, so the 400 must be coded on purpose.
- **D-06:** The default `k` is 5, the same as the CLI's `MAX_RESULTS`. Source: assumption 3 ("otherwise a sensible default is chosen") and `src/mnv/search.py`.

### Index and meeting title
- **D-07:** Results come from the saved index in `DEFAULT_INDEX_DIR` (`index/`), through the existing `load_index` and `search`. Source: API-001 ("from the saved index") and IDX-001 (`openspec/specs/index/spec.md`).
- **D-08:** The meeting title must therefore be stored in the saved index. Today `build_index` keeps only `chunks`, `file` and `meeting_id` per meeting, and the bare file name does not let the API re-read the transcript. This phase extends the saved index with the title from `Transcript.title`, because ticket 20 implements API-001 and API-001 requires the title from the saved index. Reading the title from the transcript folder at request time was rejected: then the title would not come from the saved index. Source: API-001 and ING-001 (`openspec/specs/ingest/spec.md`). How to version the format (FORMAT_VERSION) and how to treat an index built before this change: Claude's discretion for the planner, within IDX-001 (building twice gives the same ranking). — **Reversibility:** costly — indexes saved before the change lack the title and must be rebuilt with `mnv index`.

### Settled by a person (ticket 20, comment 6 by SashaMarchuk, who has write access)
These three points were open after classification: API-001 and the other sources did not settle them. The ticket owner answered them. They are locked.
- **D-09 (was OPEN-1): Title of a meeting that has none.** The title field carries the meeting id, for example `2026-11-17-incident-retro` for the `.vtt` sample. The title is never `null` and never an empty string. Source: ticket 20 comment 6, answer (1). Context: API-001 requires a title field; ING-002 (`.vtt`) gives no title.
- **D-10 (was OPEN-2): Range of k.** `k` defaults to 5 (confirms D-06) and may be 1 to 20. Any other value (0, a negative number, above 20, not an integer) returns HTTP 400 with a short message, the same as an empty `q`. Not FastAPI's 422, and no clamping. Source: ticket 20 comment 6, answer (2). Consequence: `search()` needs a result-limit parameter so the API can return up to 20; the CLI keeps at most 5 results (SRCH-001, `MAX_RESULTS`). FastAPI's default 422 for a bad `int` parameter must be turned into 400 on purpose (like D-05).
- **D-11 (was OPEN-3): Missing or damaged index.** The app still starts without a readable index. `/api/search` then returns HTTP 503 with a short message that tells the user to run `mnv index`. The error contains no transcript text. Source: ticket 20 comment 6, answer (3). Note for the planner: the existing `SearchError` messages already name `mnv index`, but the "cannot read" message embeds the OS error text; the API message must stay short and must not carry transcript content. The index is therefore loaded per request or lazily, not required at startup.

### Claude's Discretion
- JSON key names. The `Hit` field names (`meeting_id`, `speaker`, `start_seconds`, `snippet`) are the precedent.
- Module layout, for example `src/mnv/api.py`, and how the app finds the index directory in tests.
- Adding `fastapi` as a runtime dependency, and a test client such as `httpx` as a dev dependency. The ticket names FastAPI. CLAUDE.md allows this: no network calls and no API keys.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements (OpenSpec)
- `openspec/changes/add-web-ui/proposal.md`: why the web page and API exist; non-goals.
- `openspec/changes/add-web-ui/specs/api/spec.md`: API-001 (this phase). API-002 is out of scope.
- `openspec/changes/add-web-ui/specs/web/spec.md`: WEB-001 shows the meeting title, speaker, time and snippet. Context only, out of scope.
- `openspec/specs/search/spec.md`: SRCH-001, the existing search behaviour and citation fields.
- `openspec/specs/index/spec.md`: IDX-001, the saved index and the determinism rule.
- `openspec/specs/ingest/spec.md`: ING-001 (title only for `.txt`) and ING-002 (`.vtt`, no title).

### Planning
- `.planning/REQUIREMENTS.md`: API-001 entry.
- `.planning/STATE.md`: Phase 10 search decisions (idf, MAX_RESULTS, snippet, speaker).

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/search.py`: `load_index`, `search`, `Hit`, `format_time`, `make_snippet`, `SearchError`, `MAX_RESULTS`.
- `src/mnv/index.py`: `build_index` (meeting rows), `DEFAULT_INDEX_DIR`, `INDEX_FILE`, `FORMAT_VERSION`, `index_folder`.
- `src/mnv/ingest.py`: `Transcript.title` (set for `.txt`, `None` for `.vtt`).

### Established Patterns
- User-facing failures are typed exceptions (`SearchError`, `IndexBuildError`) with clear messages.
- Ranking is deterministic: ties are broken by chunk index.
- Tests use the sample data in `data/`. The API-001 scenario: `q=charged twice` returns `2026-11-03-weekly-sync` first.

### Integration Points
- `pyproject.toml`: `dependencies = []` today. FastAPI is new.
- The CLI (`src/mnv/cli.py`) must keep its behaviour, including at most 5 results.

</code_context>

<specifics>
## Specific Ideas

The API-001 scenario: `GET /api/search?q=charged twice` on the sample index returns HTTP 200, and the first result has meeting id `2026-11-03-weekly-sync`.

</specifics>

<deferred>
## Deferred Ideas

None. The discussion stayed within the phase scope.

</deferred>

---

*Phase: 13-search-api-ticket-20-api-001*
*Context gathered: 2026-12-06*
