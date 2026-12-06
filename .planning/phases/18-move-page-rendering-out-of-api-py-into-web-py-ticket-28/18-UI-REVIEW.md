# Phase 18 — UI Review

**Audited:** 2026-12-06
**Baseline:** abstract 6-pillar standards (no UI-SPEC). Refactor rule: no visual change against base `ho/20261206-065331-8f5324`.
**Screenshots:** not captured (no dev server on 3000, 5173 or 8080). Code-only audit. The phase's own PRC-001 screenshots are in `ui-check/`.
**Interaction captures:** off (workflow.ui_interaction_capture is false)

---

## Refactor check (the phase's real contract): PASS

- `git diff ho/20261206-065331-8f5324 -- src`: 2 files, +110 / -85.
- Every removed line was compared with every added line, as sorted sets. The only removed lines that do not come back are module docstrings and import lines (`from mnv.web import ...` in api.py, the old web.py docstring). Every line that renders markup or CSS (`_PAGE_STYLE`, `_render_result`, `_render_page`, both route bodies) moved without a change.
- `uv run pytest`: 401 passed. The SUMMARY says 44 responses match base 2b024a6 byte for byte. The line comparison agrees with that.
- No visual defect comes from this phase. The findings below are about pages that already existed. None of them blocks this refactor. Each is a WARNING, to go in a later ticket (CLAUDE.md: "Do only what the ticket asks").

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | The label and the button both say "Search". The error text is lowercase ("meeting not found") under a title-case heading. |
| 2. Visuals | 2/4 | The search page and the meeting page look like two different products. Error pages have no way back. |
| 3. Color | 3/4 | There are almost no colors, which is fine. Muted grey differs between pages (#555 and #666). |
| 4. Typography | 2/4 | Two font stacks (`sans-serif` and `system-ui, sans-serif`). In results, the title, speaker and time run together with only margins between them. |
| 5. Spacing | 3/4 | rem-based spacing, but each page has its own scale (40rem and 48rem wide). |
| 6. Experience Design | 3/4 | Empty, 404 and 503 states are all handled. The 404/503 pages have no link back to search, and the search page shows no result count. |

**Overall: 16/24**

---

## Top 3 Priority Fixes (all WARNING, follow-up ticket, not this phase)

1. **The two pages use different style sheets** (`_STYLE` and `_PAGE_STYLE` in `src/mnv/web.py`). When the user clicks from search to a meeting, the font, width and grey all change. Fix: merge them into one shared style block, used by `_page` and `_render_page`.
2. **The 404 and 503 meeting pages are dead ends** (`_message_page`, web.py). The user must use the browser's Back button. Fix: add an `<a href="/">Back to search</a>` in `_message_page`, and at the top of `render_meeting`.
3. **The result header is hard to scan** (`_render_result`). The title, speaker and time are inline spans, separated only by `margin-left:.5rem`. Fix: give the title more weight (bold or bigger), or use a separator. Keep the time muted.

---

## Detailed Findings

### Pillar 1: Copywriting (3/4)
- WARNING: `_render_page` has `<label for="q">Search</label>` next to `<button>Search</button>`. Saying the same word twice adds nothing. Use "Search meetings" or "Query" for the label.
- WARNING: `MEETING_NOT_FOUND = "meeting not found"` (api.py) is shown under the heading "Not found" on the HTML page. The case does not match, and the text repeats the heading. The string is shared with the JSON API, so a page-only string would be needed.
- OK: `NO_MATCHES = "No matches found."` is clear. `INDEX_UNAVAILABLE` tells the user what to do (`mnv index <folder>`).

### Pillar 2: Visuals (2/4)
- WARNING: The search page is 40rem wide with `sans-serif`. The meeting page is 48rem wide with `system-ui`. The jump is visible on every click.
- WARNING: The meeting page has no link back to search. The user can return only with the browser's Back button.
- OK: Each page has one `h1` as its focal point. The `:target` highlight (yellow background plus a 2px outline) makes the cited utterance clear without any script.

### Pillar 3: Color (3/4)
- Hardcoded colors: `#fff3b0` and `#1a1a1a` (target highlight), `#666` (meeting time) and `#555` (search time). There is no accent color, and links use the browser default.
- WARNING: Two muted greys for the same role (time). Pick one.
- `#666` on white is about 5.7:1 contrast, which passes AA.

### Pillar 4: Typography (2/4)
- Sizes: browser defaults only (h1 plus body). Weights: normal and bold (`.speaker` on the meeting page only).
- WARNING: The speaker is bold on the meeting page but normal in search results. The same data has a different style on each page.
- WARNING: There are two font-family stacks.

### Pillar 5: Spacing (3/4)
- Search: `margin:2rem auto; padding:0 1rem`, `.result{margin-bottom:1rem}`, `.5rem` gaps. Meeting: `margin:2rem auto; padding:0 1rem`, `li margin:0.5rem 0`. The values are consistent, but the max widths differ (40rem and 48rem).
- OK: `scroll-margin-top:1rem` keeps the target off the top edge. `max-width:100%` on the input keeps it inside a narrow screen.

### Pillar 6: Experience Design (3/4)
- States covered: a blank query never reads the index; no matches; 503 with no exception text; meeting 404/503 pages with fixed text and no echo of the id. All values are escaped.
- WARNING: There is no result count and no "showing top 5" note. `DEFAULT_K` silently limits the list.
- WARNING: The 404/503 pages are dead ends (see fix 2).
- No loading state is needed: the pages are rendered on the server and have no script.

Registry audit: skipped (no components.json).

---

## Files Audited
- src/mnv/web.py
- src/mnv/api.py
- git diff ho/20261206-065331-8f5324 -- src
- .planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/18-01-SUMMARY.md
- .planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/18-01-PLAN.md
