# Phase 15: Results open the meeting at the cited time (ticket 24, WEB-003) - Context

**Gathered:** 2026-12-06
**Status:** Ready for planning (OPEN-1 answered by the owner, ticket 24 comment 6)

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

### Resolved — D-08 (was OPEN-1): build on the merged pages, add only WEB-003
- **D-08:** Reading (a). WEB-001 (ticket 22), WEB-002 (ticket 23, "Meeting page"), API-001 (ticket 20) and API-002 (ticket 21) are merged to main, and this branch contains main (`git merge-base --is-ancestor main HEAD`). Add only what WEB-003 asks: each search result links to `/meetings/<id>` at the cited utterance, and the meeting view scrolls to that utterance and highlights it. Do not rebuild either page. Source: ticket 24 comment 6 (owner answer); WEB-003.
- **D-09:** An anchor per utterance is allowed (ticket 24 comment 6: "an anchor per utterance is fine"). This fits D-03: the anchor is keyed by the utterance start in seconds. The meeting page already writes `data-seconds` on each `li.utterance` (`src/mnv/web.py` `render_meeting`).
- **D-10:** The PR needs a short video or screenshots that show the highlighted line in view. Source: PRC-001 (`openspec/changes/add-web-ui/specs/contributing/spec.md`); ticket 24 comment 6.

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

### Merged code this phase builds on
- `src/mnv/api.py` (API-001, API-002, search page WEB-001, meeting route), `src/mnv/web.py` (meeting page WEB-002); tickets 20, 21, 22, 23 merged to main.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/api.py` `result_fields`: each result has `meeting_id`, `title`, `speaker`, `start_seconds`, `time`, `snippet` (API-001).
- `src/mnv/api.py` `format_time` (hh:mm:ss) and `_format_utterance` (API-002 utterances: `speaker`, int `start_seconds`, `time`, `text`).
- `src/mnv/chunking.py` `_make_chunk`: chunk start = first non-blank utterance start.

### Established Patterns
- Deterministic output, stdlib-first, tests for every change (CLAUDE.md, phase 8 D-07).
- Every value in HTML is escaped with `html.escape`; error pages never echo the id or exception text.

### Integration Points
- Search page result markup: `src/mnv/api.py` `_render_result` (docstring says "nothing is a link" today; WEB-003 changes that). The meeting id goes into a URL path, so it must be URL-encoded as well as HTML-escaped.
- Meeting view: `src/mnv/web.py` `render_meeting` (`li.utterance` with `data-seconds`, `_STYLE` for the highlight rule); route `/meetings/{meeting_id}` in `src/mnv/api.py` `create_app`.
- Existing tests to extend: `tests/test_web.py` (search page), `tests/test_web_meeting.py` (meeting page).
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
