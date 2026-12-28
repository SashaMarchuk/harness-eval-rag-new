# Phase 87 — UI review

**Audited** 2026-12-28

**Baseline** Abstract standards. No UI specification for this phase.

**Browser check** Headless Chromium confirmed the local HTTP client results.

The [search result](87-search.png) for “zebra” led to [Not found](87-zebra.png). Searching for “tiger” opened the [highlighted transcript](87-tiger.png). A direct request for an encoded traversal returned HTTP 404.

The lead directed “Decode a URL once, then check.” The search link fails for a literal escape in a local filename. This case falls outside the escape table.

## Pillar scores

| Pillar | Score | Finding |
| --- | --- | --- |
| Copywriting | 3/4 | The 404 repeats the heading and gives no recovery step. |
| Visuals | 4/4 | The title heads the transcript. The cited line has an outline. |
| Color | 3/4 | Four fixed colors cover timestamps and the citation highlight. |
| Typography | 4/4 | Headings and bold speaker names distinguish the text. |
| Spacing | 4/4 | The page uses consistent margins and wraps long text. |
| Experience design | 1/4 | A search result links to a meeting the server rejects. |

**Overall** 19/24

## Priority fixes

1. **Blocker** Align the index and meeting lookup on valid IDs. Check the search link with a synthetic filename containing a literal percent escape.
2. **Warning** Offer a link back to search on the 404 page.
3. **Warning** Use shared color values for timestamps and check the highlighted text against the background.

## Findings

1. **Copywriting** The search field has a label and the button says “Search” (web.py lines 164–166). The error page pairs “Not found” with “meeting not found” (web.py line 116, api.py line 18).
2. **Visuals** The meeting title uses a heading above an ordered list. The target rule outlines the selected line (web.py lines 42 and 106).
3. **Color** The timestamp uses two gray values. The highlight uses a yellow fill and dark outline on one target (web.py lines 42–43 and 129).
4. **Typography** The meeting page uses system fonts and two weights. Browser defaults size the heading and body. Timestamps use tabular digits (web.py lines 34 and 43–44).
5. **Spacing** Both pages use 2rem outer margins and 1rem horizontal padding. The transcript uses half-rem row margins and wraps long words (web.py lines 36–41 and 125).
6. **Experience design** The search page handles empty results and index errors (web.py lines 186–189). A local test indexed `demo%2e.txt` with a synthetic line containing “zebra”. Searching for “zebra” returned HTTP 200. Following the generated link `/meetings/demo%252e#t-1` returned HTTP 404. The index uses the file stem (index.py line 70). The link quotes it (web.py line 82). The new lookup rejects the decoded stem (api.py lines 178–180, path_checks.py lines 7–23). Keep the lead’s path restrictions and prevent unusable links.

## Files audited

`src/mnv/web.py`, `src/mnv/api.py`, `src/mnv/index.py`, `src/mnv/ingest.py`, `src/mnv/path_checks.py`, `tests/test_web.py`, `openspec/specs/web/spec.md`, `openspec/changes/quality-and-security/specs/security/spec.md`.

## Current browser check

The earlier broken link now works. The lead directed “Decode a URL once, then check.” Headless Chromium at 900 × 600 opened both results and highlighted the first line.

- [Zebra search](87-live-search-zebra.png) opened [demo%2e](87-live-zebra.png) at `/meetings/demo%252e#t-1`.
- [Tiger search](87-live-search-tiger.png) opened [ordinary](87-live-tiger.png) at `/meetings/ordinary#t-1`.
- [Encoded traversal](87-live-404.png) returned HTTP 404.
- With `index.json` linked outside the index folder, [search](87-live-search-503.png) and [meeting](87-live-meeting-503.png) returned HTTP 503 and showed the rebuild command.

| Area | Score | Observation |
| --- | --- | --- |
| Copywriting | 3/4 | The missing meeting message repeats the heading. |
| Visuals | 4/4 | The outline marks the linked line. |
| Color | 3/4 | The timestamp has lower contrast than the speaker name. |
| Typography | 4/4 | Bold names distinguish speakers. |
| Spacing | 4/4 | Each snippet sits below the meeting details. |
| Experience design | 4/4 | Both links opened the intended line. |

Total 22/24.
