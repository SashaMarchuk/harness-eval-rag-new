# Phase 17: Meeting page: /meetings/<id> (ticket 23, WEB-002) - Context

**Gathered:** 2026-12-06
**Status:** Ready for planning (ticket 23 questions answered by the ticket owner, ticket 23 comment 3; classify step found nothing open)

<domain>
## Phase Boundary

This phase delivers WEB-002 (Meeting view page): an HTML page at `/meetings/<id>`. The requirement text is in `openspec/changes/add-web-ui/specs/web/spec.md`; read it there. It is not restated here.

In scope: this one server-rendered HTML page and its 404 page for an unknown id. Out of scope: the search page WEB-001 (ticket 22, phase 14), scrolling to and highlighting a cited utterance WEB-003 (ticket 24, phase 15), a meeting list page, pagination, login, a loading state, and any change to the JSON API contract.

</domain>


<decisions>
## Implementation Decisions (settled by the sources)

- **D-01: One data source.** The page reads the meeting through the same code as `GET /api/meetings/<id>` (API-002, phase 12, `src/mnv/api.py`). Do not build a second loader or re-read transcript files. Extracting the lookup from the `api_meeting` route into a shared helper is allowed, as long as `tests/test_api_meeting.py` keeps passing unchanged. Source: ticket 23 comment 3, answer 2.
- **D-02: Picked by URL only.** The page is reached at `/meetings/<id>`, where `<id>` is the meeting id (transcript file name without extension, ING-003). No meeting list or index page. Source: ticket 23 comment 3, answer 3.
- **D-03: Each line shows speaker, time as `hh:mm:ss`, and text**, in the order API-002 returns them. The whole transcript is on one page; no pagination. Source: ticket 23 comment 3, answer 4; WEB-002 ("in order"); `format_time` in `src/mnv/search.py`.
- **D-04: The page shows the meeting title.** When a meeting has no title, the title is the meeting id, as API-002 already returns it (`title or meeting_id`, phase 12 D-09). Source: WEB-002; `src/mnv/api.py`.
- **D-05: An unknown id gives an HTML 404 page** (HTTP status 404). Source: ticket 23 comment 3, answer 5.
- **D-06: Done means the WEB-002 scenario works** (`/meetings/2026-11-10-product-review` shows the title and every utterance with speaker and time) and D-05 holds. Server-rendered; no loading state; no login (proposal non-goals). Source: ticket 23 comment 3, answer 5; `openspec/changes/add-web-ui/proposal.md`.
- **D-07: A missing or damaged index keeps the reused API-002 behaviour:** HTTP 503 with the fixed `INDEX_UNAVAILABLE` message, never the exception text. This follows from D-01; it is not a new requirement. Source: `src/mnv/api.py`.
- **D-08: Transcript text is untrusted.** Title, speaker and text must be HTML-escaped on the page. Source: project security rules (CLAUDE.md global); transcripts are user files.

### Claude's Discretion
- How the HTML is rendered (stdlib string building with `html.escape`, or a template library). Adding a dependency touches `pyproject.toml`, which is on the human-review path; prefer no new dependency.
- Exact markup and minimal styling, element ids/classes. Keep markup simple so WEB-003 (phase 15) can later target an utterance by its time.
- How the PR screenshot (PRC-001) is produced; that belongs to the ui-check and ship steps, not to execution.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements (OpenSpec change `add-web-ui`)
- `openspec/changes/add-web-ui/proposal.md` — why, FastAPI, non-goals (no login, no editing, no upload)
- `openspec/changes/add-web-ui/specs/web/spec.md` — WEB-002 (this phase); WEB-001 and WEB-003 (siblings)
- `openspec/changes/add-web-ui/specs/api/spec.md` — API-002, the data source this page reuses
- `openspec/changes/add-web-ui/specs/contributing/spec.md` — PRC-001 (the PR needs a screenshot)
- `openspec/changes/add-web-ui/design.md` — does not exist for this change.

### Current behaviour
- `openspec/specs/ingest/spec.md` — ING-001..003 (title, order, meeting id)
- `openspec/specs/index/spec.md` — IDX-001 (saved index)
- `openspec/specs/search/spec.md` — SRCH-001 (time format precedent)

### Prior phases
- `.planning/phases/12-meeting-api-get-api-meetings-id-ticket-21-api-002/12-CONTEXT.md` — meeting endpoint decisions (order, title fallback, 404, 503)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/api.py`: `create_app(index_dir)`, route `/api/meetings/{meeting_id}`, `_format_utterance`, `MEETING_NOT_FOUND`, `INDEX_UNAVAILABLE`.
- `src/mnv/search.py`: `load_index`, `format_time`.
- `data/2026-11-10-product-review.txt`: the scenario meeting.
- `tests/test_api_meeting.py`: fixtures that build an index into `tmp_path` and use `TestClient(create_app(...))`.

### Integration Points
- Ticket 22 (phase 14, WEB-001 search page) and ticket 24 (phase 15, WEB-003) run in parallel lanes and also add HTML routes to the same app. Expect merge conflicts in `src/mnv/api.py`; keep the meeting page self-contained to make them small.

</code_context>

<specifics>
## Specific Ideas

- Scenario: `/meetings/2026-11-10-product-review` shows the title "Product review — 2026-11-10" and every utterance with speaker and time (WEB-002).
- Unknown id: `/meetings/no-such-meeting` returns an HTML page with status 404.

</specifics>

<deferred>
## Deferred Ideas

None — the ticket stayed within phase scope.

</deferred>

---

*Phase: 17-meeting-page-meetings-id-ticket-23-web-002*
*Context gathered: 2026-12-06*
