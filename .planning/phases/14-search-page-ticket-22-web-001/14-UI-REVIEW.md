# Phase 14 — UI Review

**Audited:** 2026-12-06
**Baseline:** abstract 6-pillar standards (no UI-SPEC.md), graded for a deliberately plain page (styling beyond simple is out of scope)
**Screenshots:** not captured (code-only audit; no dev server was started, `uvicorn` is not installed per the summary)
**Interaction captures:** off (workflow.ui_interaction_capture is false). Interaction findings are code-derived.

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Fixed strings match the contract; fields unlabeled, no placeholder, no result context |
| 2. Visuals | 2/4 | Title, speaker and time are three same-weight inline spans; no focal point in a result |
| 3. Color | 3/4 | One hardcoded grey (#555), good contrast; nothing else |
| 4. Typography | 2/4 | No type scale at all; all result text is browser default size and weight |
| 5. Spacing | 3/4 | Consistent rem values; inline margins used instead of structure |
| 6. Experience Design | 3/4 | Blank, no-match and 503 states all handled and escaped; weak error signalling and no focus aid |

**Overall: 16/24**

---

## Top 3 Priority Fixes

1. **Result title is not distinguished from speaker and time** — a user scanning five results sees `Title Speaker 00:12:34` as one run of equal text, so the meeting is hard to pick out — make `.title` `font-weight:bold` (and optionally `display:block`), keep `.speaker` and `.time` as smaller or grey meta text (`api.py:158-165`, `168-177`).
2. **503 and no-match messages look identical and are not announced** — both use `<p class="message">` (`api.py:182`); a missing-index failure reads like a normal note and a screen reader gets no alert — emit `role="alert"` (or a `.error` class) when the status is 503, keep the plain `<p>` for no matches.
3. **Result metadata has no labels or separators** — `Alice` and `00:12:34` sit next to the title with only left margins (`api.py:164-165`), so the time reads as a stray number — add a visible separator or small labels (for example `Alice · 00:12:34`) in a single `.meta` span.

Further, lower priority:
4. The form has no `placeholder` or `autofocus`; a blank page gives no hint of what to type (`api.py:196-198`).
5. A whitespace-only query returns the page with an empty box (`api.py:231-232`), so the typed spaces are discarded. Harmless, but it gives no feedback.
6. The `Search` label and the `Search` button carry the same text (`api.py:196`, `198`). Use `Search meetings` for the label or `Go` is not needed; just make the label distinct.
7. The no-match text does not echo the query (`No matches found.` only, fixed by D-13). The input still shows the query, so this is acceptable and not a defect.

---

## Detailed Findings

### Pillar 1: Copywriting (3/4)
- Fixed strings are as decided: `No matches found.` (D-13), `INDEX_UNAVAILABLE` for 503 (D-11), page title and `h1` `Search meetings`, button `Search` (`api.py:192-198`). Not generic ("Submit" and "OK" are absent).
- WARNING: no placeholder or helper text on an empty page (`api.py:197`); first-time users get a bare box.
- WARNING: label and button both say `Search` (`api.py:196`, `198`).
- WARNING: result values have no labels; the time is a bare `hh:mm:ss` (`api.py:174`). Fine for a plain page, but ambiguous.
- No result-count line, so the user cannot tell "5 results" from "5 is the cap". Minor.

### Pillar 2: Visuals (2/4)
- WARNING: there is no focal point within a result. `.title`, `.speaker` and `.time` are sibling `<span>`s; only `.time` differs (grey) (`api.py:163`). The title has no CSS rule at all, so the most important field has the weakest styling.
- The page-level hierarchy is acceptable: `h1`, then the form, then an ordered list. Using `<ol>` suits ranked results.
- Form control is labelled with a real `<label for="q">` (`api.py:196`). No icon-only buttons exist, so no aria-label gap.
- `.snippet` is a `<p>` inside `li`, so it drops to its own line; the header line above it is the only grouping. Acceptable.

### Pillar 3: Color (3/4)
- One hardcoded colour: `#555` on `.time` (`api.py:163`), about 7.4:1 on white, passes WCAG AA.
- Everything else uses browser defaults. No accent exists, so the 60/30/10 split is not applicable. No `bg-primary` classes are present (no Tailwind).
- WARNING (minor): colour is the only differentiator for the time. No `color-scheme` is declared, so dark-mode behaviour is the browser default; the fixed `#555` would be low-contrast if a user agent forced a dark canvas.

### Pillar 4: Typography (2/4)
- Sizes used: none declared. Only `font-family:sans-serif` is set (`api.py:159`). Result text, snippet and meta all render at the default size.
- Weights used: none declared; only the default heading bold from `h1`.
- WARNING: with no declared scale the page cannot make the title stand out (see Visuals). One `font-weight:600` and one smaller meta size would fix it within the "simple" scope.
- Positive: few distinct sizes and weights, so it is far from sprawling.

### Pillar 5: Spacing (3/4)
- All values are rem and consistent: `2rem`, `1rem`, `1.2rem`, `.5rem`, `20rem`, `40rem` (`api.py:159-164`). No arbitrary px.
- WARNING: `margin-left:.5rem` on inline spans is the only separation between fields (`api.py:163-164`). If a title wraps, the speaker and time can start at the line start with a stray left indent. A flex or `display:block` meta line avoids this.
- `input` width `20rem` with `max-width:100%` and a viewport meta tag (`api.py:160`, `191`) handles 375px phones. Not verified with a screenshot.

### Pillar 6: Experience Design (3/4)
- State coverage is complete: blank or missing `q` gives the plain 200 page without reading the index (`api.py:231-232`); no match gives the message (`api.py:238-239`); missing or damaged index gives 503 with the form and typed query kept (`api.py:235-237`); results (`api.py:240`).
- Safety: every dynamic value, including the echoed `q` in the attribute, goes through `escape` (`api.py:172-175`, `197`). The exception text is never shown.
- WARNING: the 503 state is not marked up as an error (no `role="alert"`, no class), see fix 2.
- WARNING: no `autofocus`, no placeholder. Each search is a full page load; with no JavaScript that is expected and acceptable.
- No loading state needed (synchronous, no JS). No destructive actions. Results are intentionally not links (D-15).
- Not verified in a browser: D-16 requires a PR screenshot, still pending per the summary.

---

## Files Audited
- src/mnv/api.py (lines 150-240: `_search_results`, `_PAGE_STYLE`, `_render_result`, `_render_page`, `index_page`)
- .planning/phases/14-search-page-ticket-22-web-001/14-01-SUMMARY.md
- .planning/phases/14-search-page-ticket-22-web-001/14-CONTEXT.md
- tests/test_web.py (not re-read; the summary reports 21 passing tests)
