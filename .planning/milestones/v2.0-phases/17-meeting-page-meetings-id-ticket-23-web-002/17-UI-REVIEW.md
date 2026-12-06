# Phase 17 — UI Review

**Audited:** 2026-12-06
**Baseline:** abstract 6-pillar standards (no UI-SPEC), scoped by 17-CONTEXT.md
**Screenshots:** not captured (code-only audit, per orchestrator)
**Interaction captures:** off

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Fixed, safe 404/503 pages; heading "Not found" is generic, no way back |
| 2. Visuals | 3/4 | Clear h1 and speaker/time hierarchy; speaker and text run inline, long text hard to scan |
| 3. Color | 3/4 | Neutral; one hardcoded grey `#666` on white (~5.7:1, passes AA) but no dark-mode handling |
| 4. Typography | 3/4 | System font, 1 weight change, no size scale; no line-height set |
| 5. Spacing | 3/4 | Consistent rem values, 48rem measure; spacing is minimal and unscaled |
| 6. Experience Design | 3/4 | 404/503 handled, escaping correct; no landmarks, no dark mode, no empty-transcript state |

**Overall: 18/24**

No BLOCKER found. All findings are WARNING or suggestion.

---

## Top 3 Priority Fixes

1. **Empty transcript renders a bare empty list** — a meeting with zero utterances shows only the title, which reads as broken (WARNING). Add a fixed line such as "No utterances." when `meeting["utterances"]` is empty (`src/mnv/web.py:44-52`).
2. **Speaker and text share one inline run** — with long utterances the speaker label is lost in wrapped text (WARNING). Use a `display:grid` / hanging layout for `li.utterance` so time and speaker form a column and text wraps beside it (`web.py:17-21`).
3. **No way back from the 404/503 page and no semantic landmarks** — dead end for a URL-only app (WARNING, minor). Wrap the body in `<main>`; for the error pages the heading and message are enough given "no list page" (D-02), so only `<main>` is a firm fix. Set `line-height: 1.5` on body for readability.

---

## Detailed Findings

### Pillar 1: Copywriting (3/4)
- `web.py:62,67`: headings "Not found" and "Index unavailable" are fixed strings; messages come from `MEETING_NOT_FOUND` / `INDEX_UNAVAILABLE` constants, never the id or exception text (D-05, D-07 met).
- WARNING: "Not found" is generic; the message text carries the meaning. Acceptable for scope.
- Suggestion (out of scope): a hint like "Check the meeting id in the link".
- No generic CTAs (Submit/OK) exist; page has no actions.

### Pillar 2: Visuals (3/4)
- `web.py:52`: single `h1` title is the focal point; time is grey, speaker bold, text normal. Hierarchy works.
- WARNING: `web.py:45-49` puts time, speaker and text in one inline flow. Wrapped lines return under the time column, so long transcripts are harder to scan.
- No icon-only controls, so no aria-label gaps.
- Order is preserved as given (D-03).

### Pillar 3: Color (3/4)
- Only two colors: default text and `#666` for time (`web.py:19`). Hardcoded, not a custom property. Contrast against white is about 5.7:1, passes AA.
- WARNING: no `color-scheme` / `prefers-color-scheme`; default browser colors are kept, so dark-mode users get the browser default and the `#666` time stays readable but lower contrast on dark. Suggestion: `color-scheme: light dark` and `color: GrayText`.
- No accent color; 60/30/10 not applicable.

### Pillar 4: Typography (3/4)
- `web.py:11`: `system-ui, sans-serif`. Sizes come only from browser defaults (h1 and body), weights: bold for speaker only. Disciplined.
- WARNING: no `line-height`; dense transcripts read better at about 1.5.
- `tabular-nums` on time is a good detail.
- `white-space: pre-wrap` on h1/speaker/text preserves transcript whitespace (WR-02); deliberate.

### Pillar 5: Spacing (3/4)
- Values used: `2rem`, `1rem`, `0.5rem`, max-width `48rem`. All rem, no arbitrary px.
- Responsive: viewport meta present; `overflow-wrap:anywhere` prevents horizontal overflow on narrow screens (375px).
- WARNING: gap between utterances (0.5rem) equals no grouping for same-speaker runs; fine for scope.

### Pillar 6: Experience Design (3/4)
- Route `api.py:204-213`: 404 gives HTML 404, 503 gives HTML 503, success gives page. Status codes correct.
- All dynamic strings pass through `escape` (title, time, speaker, text); `data-seconds` is `int()`-cast. XSS-safe (D-08).
- Same loader as the API (D-01). `data-seconds` gives WEB-003 a hook without adding the feature.
- WARNING: empty utterance list has no message.
- WARNING: no `<main>` landmark; `<ol>` is semantic, which is good.
- No loading or login by decision. Not scored against.

---

## Files Audited
- `src/mnv/web.py`
- `src/mnv/api.py` (lines 150-215)
- `.planning/phases/17-meeting-page-meetings-id-ticket-23-web-002/17-CONTEXT.md`
