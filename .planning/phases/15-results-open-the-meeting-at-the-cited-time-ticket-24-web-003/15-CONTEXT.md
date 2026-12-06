# Phase 15: Results open the meeting at the cited time (ticket 24, WEB-003) - Context

**Gathered:** 2026-12-06
**Status:** Blocked: OPEN-1 needs a person before planning

<domain>
## Phase Boundary

Each search result links to the meeting view at the cited utterance. The meeting view scrolls to that utterance and highlights it. The full requirement text is WEB-003 in `openspec/changes/add-web-ui/specs/web/spec.md`.
Out of scope (working brief, ticket 24 comment 3): search ranking, result content, and unrelated meeting page changes.

</domain>

<decisions>
## Implementation Decisions

### Requirement status
- **D-01:** WEB-003 is a real requirement in OpenSpec, not only a tracking ID. Ticket assumption 4 ("the ticket does not depend on its contents") is wrong. Source: `openspec/changes/add-web-ui/specs/web/spec.md`, `.planning/REQUIREMENTS.md`, CLAUDE.md.

### What a result points to
- **D-02:** The cited utterance is the first non-blank utterance of the result's chunk. Its start equals the result's `start_seconds`. Source: WEB-003 ("at the cited utterance"; scenario "cited at `00:01:02`"); `src/mnv/chunking.py` `_make_chunk` (`start_seconds=group[0].start_seconds`); ING-003 blank-skip (phase 9).
- **D-03:** The link names the cited utterance by its start time in seconds, not by an utterance index. Exact URL form (fragment or query parameter) is Claude's discretion. Source: WEB-003 names the target by time ("opens the meeting at the cited time", scenario `00:01:02`); API-001 results carry `meeting_id`, `start_seconds` and `time` but no utterance index (branch t20 `src/mnv/api.py` `result_fields`); API-002 utterances carry `start_seconds` (branch t21 `src/mnv/api.py`); the brief puts "result content" out of scope, so adding an index to results is not allowed. — **Reversibility:** costly — the link form becomes a URL contract between the search page and the meeting view.
- **D-04:** The page to open is `/meetings/<id>`. Source: WEB-002.
- **D-05:** If several utterances of one meeting share the cited start second, the first of them in transcript order is the target. Source: WEB-003 scenario names the target as "the utterance at `00:01:02`", so time identifies it. Whole-second starts come from phase 07 (WebVTT starts truncated). The sample data has no such collision (`data/2026-11-17-incident-retro.vtt`). See Deferred for the rare cross-chunk case.

### Highlight and scroll
- **D-06:** Any clearly visible highlight on the target utterance is acceptable. Source: WEB-003 says only "highlight"; ticket 24 comment 2, assumption 5.
- **D-07:** No browser test framework is added. Tests check the result link and the meeting HTML (target element id or marker, highlight class or rule) with the FastAPI test client. Source: working brief "Automated, if the project has web tests" (none exist); CLAUDE.md "no network calls", "keep it small"; ticket 21 comment 11 approves only fastapi and httpx2 ("Nothing else").

### Claude's Discretion
- URL form for the time (D-03), element ids, and whether scroll and highlight use a URL fragment with CSS `:target`, server-side marking, or a small script, as long as D-07 tests can prove the target and highlight.

### Open (needs a person) — OPEN-1: the pages this phase changes do not exist
This branch (base 931b4ff) has no FastAPI app, no search page (WEB-001) and no meeting view (WEB-002). WEB-001 is ticket 22, blocked on its own OPEN-1. API-001 (ticket 20) and API-002 (ticket 21) are unmerged in their lanes. No ticket for WEB-002 exists in this run (orch/ has tickets 20, 21, 22, 24). No harness or project document says whether one ticket may wait for another (`.harness/README.md` has no rule). CLAUDE.md says "Do only what the ticket asks".
Readings:
- (a) `[auto]` pick, not adopted: wait until WEB-001, WEB-002, API-001 and API-002 are merged; then add only the link, scroll and highlight. Needs a WEB-002 ticket first.
- (b) Build a minimal meeting view and result links in this phase. Overlaps WEB-002 and ticket 22.
- (c) Make this phase cover WEB-002 as well (owner widens the ticket), then build on ticket 22 once it lands.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `openspec/changes/add-web-ui/specs/web/spec.md` — WEB-003 (this phase), WEB-001 (search page), WEB-002 (meeting view)
- `openspec/changes/add-web-ui/specs/api/spec.md` — API-001 result fields, API-002 utterance fields
- `openspec/changes/add-web-ui/specs/contributing/spec.md` — PRC-001: the PR needs a screenshot or short video
- `openspec/changes/add-web-ui/proposal.md` — "A result opens the meeting at the cited time"
- `openspec/specs/ingest/spec.md` — ING-002 (WebVTT), ING-003 (chunking, chunk start)
- No `design.md` exists for the change.

### Sibling lanes (same run)
- Branch harness/20261206-021755-f575db/t20, `.planning/phases/13-search-api-ticket-20-api-001/13-CONTEXT.md` — owns the FastAPI app and `/api/search`
- Branch harness/20261206-021755-f575db/t21, `.planning/phases/12-meeting-api-get-api-meetings-id-ticket-21-api-002/12-CONTEXT.md` — `/api/meetings/{id}`, utterances in the saved index
- Branch harness/20261206-021755-f575db/t22, `.planning/phases/14-search-page-ticket-22-web-001/14-CONTEXT.md` — search page, blocked

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/search.py` `Hit` (meeting_id, speaker, start_seconds, snippet, score) and the `hh:mm:ss` time formatting (`format_time` on branch t20).
- `src/mnv/chunking.py` `_make_chunk`: chunk start = first non-blank utterance start.

### Established Patterns
- Deterministic output, stdlib-first, tests for every change (CLAUDE.md, phase 8 D-07).

### Integration Points
- Search page result markup (WEB-001, ticket 22) and the meeting view template (WEB-002, no ticket yet). Neither exists on this branch.

</code_context>

<specifics>
## Specific Ideas

WEB-003 scenario: clicking a result cited at `00:01:02` of the weekly sync opens the meeting view with that utterance highlighted and in view.

</specifics>

<deferred>
## Deferred Ideas

- Cross-chunk same-second collision: a WebVTT cue at 61.2 s ending one chunk and a cue at 61.8 s starting the next chunk both have start 61. With D-05 the link would land on the earlier cue. A fix needs an utterance index in API-001 results, which is out of scope here. New ticket if it matters.

</deferred>

---

*Phase: 15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003*
