# Phase 15 — UI Review

**Audited:** 2026-12-06
**Baseline:** abstract 6-pillar standards (no UI-SPEC.md)
**Screenshots:** not captured by the auditor (audit only, no dev server run). Reviewed the four existing PNGs in `ui-check/` (search results, long-meeting target, two weekly-sync targets). Desktop width only; no mobile or tablet capture exists.
**Interaction captures:** off (workflow.ui_interaction_capture is false). Interaction findings are code-derived plus the static PNGs.

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Link text is the meeting title only; nothing tells the user the click jumps to the cited time |
| 2. Visuals | 3/4 | Highlight is strong and in view, but the target sits flush at the top with no context line above |
| 3. Color | 3/4 | Highlight pair is accessible; link color is the browser default and the new hex values are hard-coded |
| 4. Typography | 3/4 | No new type styles; time stays the muted grey, fine |
| 5. Spacing | 3/4 | `scroll-margin-top: 1rem` is too small to show context; outline-offset is clean |
| 6. Experience Design | 2/4 | No script-free fallback for collisions, no mobile proof, no back path from the meeting page |

**Overall: 17/24**

---

## Top 3 Priority Fixes

1. **WARNING: Target line lands at the very top of the viewport with no context** — user sees the cited line but not what came before it (`15-long-meeting-target.png`: the previous line is cut off at the edge). Raise `scroll-margin-top` on `li.utterance` in `src/mnv/web.py:24` to about `30vh` or `6rem` so one or two earlier lines show.
2. **WARNING: Link affordance hides the destination time** — in `src/mnv/api.py:172-178` only the title is linked and the time `00:00:05` is a separate grey span. Users cannot tell that the click opens the meeting at that time. Make the time part of the link (for example "Weekly sync — 2026-11-03 at 00:00:05") or add `title`/`aria-label` text. Keep one link per result, because tests assert exactly one.
3. **WARNING: No mobile or narrow-viewport evidence for the highlight** — all four PNGs are 900 px wide. The `:target` outline with `outline-offset: 2px` can clip at the 1rem body padding on 375 px. Capture 375 px and check that the outline is not cut at the left edge; if it is, use `box-shadow` or add padding to `li.utterance`.

Further minor items: the meeting page has no link back to search (pre-existing, but the new flow makes it matter); the same-second collision lands on the first line only (documented as deferred in CONTEXT, so noted, not scored down).

---

## Detailed Findings

### Pillar 1: Copywriting (3/4)
- `src/mnv/api.py:175` link text is `escape(result["title"])`. It is a real label, not "Click here", which is good.
- The cited time is rendered in `.time` (`api.py:177`) outside the link. The destination is not announced in text. Screen reader users hear only the title for each link, and every result from the same meeting sounds the same ("Weekly sync — 2026-11-03" twice in `15-search-results.png`). This is the main copy defect.
- No new empty or error copy was added; none needed.

### Pillar 2: Visuals (3/4)
- Highlight `#fff3b0` background plus a 2 px `#1a1a1a` outline (`web.py:25`) is clearly the focal point in `15-long-meeting-target.png`. The line is in view. Two cues (fill and outline) means it still shows if one is lost (forced-colors keeps outlines).
- The line sits about 12 px from the top edge; the line above is clipped. Context is lost.
- The search results show title links as default blue and underlined; consistent with the unstyled page but looks unfinished beside the grey time.
- No icon-only controls were added.

### Pillar 3: Color (3/4)
- New colors: `#fff3b0` and `#1a1a1a` in `web.py:25`. Both are hard-coded hex (two uses, one place). Dark text on pale yellow is high contrast. The grey `.time` `#666` on `#fff3b0` is about 5:1, so it passes AA.
- Link color is the browser default blue/purple (visited). No accent is overused; there is no 60/30/10 system to violate because the page is unstyled.

### Pillar 4: Typography (3/4)
- No new font sizes or weights. Existing set: system-ui body, bold speaker, tabular-nums time. `.speaker` and `.text` use `pre-wrap` (pre-existing).
- The search page uses `sans-serif`, the meeting page `system-ui`. Small inconsistency across the two pages (pre-existing, visible when a user clicks through).

### Pillar 5: Spacing (3/4)
- `li.utterance { margin: 0.5rem 0; scroll-margin-top: 1rem; }` and `outline-offset: 2px` are rem/px values on a small scale; no arbitrary values.
- 1rem scroll margin is the cause of fix 1. Outline extends 2 px + 2 px beyond the box; against `padding: 0 1rem` on body this is safe on desktop (seen in PNG) but unverified at 375 px.

### Pillar 6: Experience Design (2/4)
- Strength: no script, so scroll and highlight work from the URL fragment. Pasted and shared links work. Meeting id is percent-encoded and tested (`test_result_link_quotes_and_escapes_the_meeting_id`).
- Gap: only the first utterance of a second gets an id (D-05). A second cue in the same second cannot be targeted; accepted in CONTEXT, but the user cannot tell which of two same-second lines was cited.
- Gap: `:target` highlight is cleared only by navigating away. There is no visible way to dismiss or move on, and no "back to search" link on the meeting page.
- Gap: a link to a second with no matching id (stale index, title-only meeting) opens at the top with no highlight and no message. Tests cover title-only meetings, but the user gets no feedback.
- Gap: the D4 coverage item is marked `human_judgment: true` and verified only at one viewport size by the executor's eye. No keyboard-focus screenshot of the new link exists; default focus ring is relied on.
- Registry audit: skipped (no `components.json`).

---

## Files Audited
- `src/mnv/web.py` (`_STYLE`, `utterance_anchor`, `meeting_href`, `render_meeting`)
- `src/mnv/api.py` (`_PAGE_STYLE`, `_render_result`, `_render_page`)
- `.planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-search-results.png`
- `.planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-long-meeting-target.png`
- `15-01-SUMMARY.md`, `15-01-PLAN.md` (not separately re-read beyond the summary), `15-CONTEXT.md`
