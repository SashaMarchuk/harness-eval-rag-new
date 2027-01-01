# Phase 104 — UI Review

**Audited:** 2026-12-30
**Baseline:** Six GSD criteria and the web scenarios in SEM-006 and WEB-001 through WEB-003.
**Screenshots:** [Search](../../../docs/audit/citation-search.png) and [meeting](../../../docs/audit/citation-meeting.png) from the sample store.
**Interaction captures:** off

## Browser check

Playwright submitted “charged twice” and followed the first meeting link in Chromium. The cited row had a yellow fill and solid outline at all four sizes. Both pages fit the viewport width. At 375 × 812 the position wrapped onto its own line. At 375 × 360 the page scrolled 431 pixels and the row occupied pixels 16 through 70. The desktop and tablet views already showed the row.

## Pillar Scores

| Pillar | Score | Key finding |
|---|---|---|
| Copywriting | 3/4 | The number beside the time lacks a label. |
| Visuals | 3/4 | Repeated titles share the same link text. |
| Color | 3/4 | The target has a contrasting outline and a fixed background. |
| Typography | 4/4 | Bold speaker names and tabular times aid scanning. |
| Spacing | 3/4 | The two pages handle long strings differently. |
| Experience design | 3/4 | The page handles errors but uses browser feedback during search. |

**Overall: 19/24**

## Top 3 Priority Fixes

1. Label the position as “Utterance 7” so readers can distinguish it from the result rank.
2. Include the speaker and time in each link’s accessible name to distinguish repeated titles.
3. Apply the meeting page’s wrapping rule to long search titles and snippets.

## Detailed Findings

### Copywriting (3/4)

**WARNING** — The ordered list adds a rank beside a second number such as “#7” (src/mnv/web.py:157–162). The form has an explicit label and button, and the empty state says “No matches found” (lines 30, 187–189). The query length error uses the parameter name “q” (src/mnv/api.py:31).

### Visuals (3/4)

**WARNING** — The title is the sole link. Multiple matches from one meeting can look identical in a list of links (src/mnv/web.py:158–162). The transcript draws an outline around the entire target row (lines 45–47).

### Color (3/4)

**WARNING** — Four fixed colors appear in the two style blocks (src/mnv/web.py:46–48, 145). The pale yellow fill and dark outline distinguish one target. The two timestamp shades differ between views. A shared timestamp color would simplify maintenance.

### Typography (4/4)

The styles use browser heading and body sizes with one explicit weight, bold for speakers (src/mnv/web.py:37, 48–49, 141). Tabular numerals align transcript timestamps. A line break separates translated text from its source (lines 92–93).

### Spacing (3/4)

**WARNING** — Both pages use 1rem side padding and 2rem vertical margins. Transcript rows have 0.5rem gaps and 1rem of scroll clearance (src/mnv/web.py:39–47). The meeting body allows breaks within long strings. The search body lacks that rule, so a long token can extend beyond the screen (lines 41, 141–146).

### Experience Design (3/4)

**WARNING** — The native GET form relies on browser progress feedback during a slow search (src/mnv/web.py:186–190). The handlers cover blank queries, empty results, invalid input and unavailable stores (lines 202–227). The position fragment maps to a single timestamp span even for untimed rows (lines 75–80, 103–118). The earlier WebKit check in 104-02-SUMMARY.md recorded 421 pixels of scrolling. This source review found no blocker.

## Files Audited

- src/mnv/web.py
- src/mnv/api.py
- tests/test_web.py
- tests/test_web_meeting.py
- tests/test_citations_model.py
- openspec/changes/one-store/specs/semantic-search/spec.md
- openspec/specs/web/spec.md
- Phase 104 plans, summaries and context
