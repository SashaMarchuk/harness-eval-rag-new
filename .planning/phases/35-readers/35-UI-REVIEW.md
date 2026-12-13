# Phase 35 — UI Review

**Audited:** 2026-12-14
**Baseline:** abstract 6-pillar standards (no UI-SPEC.md for this phase)
**Screenshots:** not captured by this audit (no dev server; ingestion phase). Reviewed the three existing PRC-001 captures in `.planning/phases/35-readers/ui-check/` (35-search-unknown-time.png, 35-meeting-untimed.png, 35-meeting-speakerless-timed.png).
**Interaction captures:** off (workflow.ui_interaction_capture is false). All interaction findings come from the code.

Scope: the diff `ho/20261213-141554-861d36...HEAD -- src/mnv/web.py` (the `meeting_href` change for untimed hits, and `render_meeting` without `id` or `data-seconds` for untimed utterances). The `Unknown` and `--:--:--` values come from `src/mnv/search.py:21-22` and `format_time`.

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | `Unknown` and `--:--:--` are clear, but `--:--:--` has no accessible text and reads as punctuation to a screen reader |
| 2. Visuals | 3/4 | Missing values look the same as real values; a bold `Unknown` on the meeting page looks like a real speaker name |
| 3. Color | 4/4 | No new colors; the existing grays `#666` and `#555` pass WCAG AA on white |
| 4. Typography | 3/4 | No new styles; the speaker is bold on the meeting page and regular on the search page (an older inconsistency, now more visible) |
| 5. Spacing | 4/4 | No spacing change; `--:--:--` keeps the 8-character time column, so rows stay aligned |
| 6. Experience Design | 3/4 | An untimed hit opens the top of the meeting page and does not show which utterance matched |

**Overall: 20/24**

---

## Top 3 Priority Fixes

1. **WARNING: an untimed search hit lands at the top of the meeting page** (`src/mnv/web.py:70-78`, `:137`). On a long untimed transcript the user must scan the whole page for the match. Fix (new ticket): give every utterance an index anchor such as `#u-<n>`, and link untimed hits to it.
2. **WARNING: `--:--:--` has no accessible meaning** (`src/mnv/web.py` meeting `<span class="time">` and search `.time`). A screen reader announces "dash dash colon". Fix: when the time is missing, render `<span class="time" title="No time" aria-label="No time">--:--:--</span>`.
3. **WARNING: a missing speaker looks like a real speaker named "Unknown"** (meeting page `.speaker { font-weight: bold; }`, `src/mnv/web.py:44`). A real participant could have this name. Fix: add a class such as `speaker missing` for null speakers and style it in muted italic (`color:#666; font-style:italic; font-weight:normal`).

---

## Detailed Findings

### Pillar 1: Copywriting (3/4)
- PASS: `Unknown` (`search.py:21`) is plain English and the same in the API, CLI and both pages.
- PASS: `--:--:--` (`search.py:22`) has the same width as `hh:mm:ss`, so it reads as "time missing".
- WARNING: no text explains the placeholder to assistive technology (see fix 2).
- WARNING: in 35-meeting-untimed.png every row starts with `--:--:-- Unknown`. That repeats 16 characters of noise per line. When a whole meeting has no times and no speakers, a page note ("This transcript has no times or speakers") plus hidden columns would read better. This is a suggestion for a new ticket.

### Pillar 2: Visuals (3/4)
- WARNING: the meeting page shows `Unknown` in bold, the same weight as a real name (35-meeting-untimed.png). The missing value has the strongest visual weight on the line (fix 3).
- PASS: the time stays muted gray, so the text is still the focus of each row.
- PASS: the search page keeps its hierarchy: link, speaker, gray time, then the snippet (35-search-unknown-time.png).

### Pillar 3: Color (4/4)
- No new colors in the diff. `.time` uses `#666` on the meeting page (about 5.7:1) and `#555` on the search page (about 7.5:1). Both pass AA.
- Note: the two pages use two different grays for the same role (`web.py:43` and `:129`). This predates the phase.

### Pillar 4: Typography (3/4)
- No new sizes or weights in the diff.
- WARNING (older issue): the speaker is bold on the meeting page (`web.py:44`) and regular on the search page (`web.py:130`). With `Unknown` on both pages, this mismatch is now easy to see side by side.
- PASS: `font-variant-numeric: tabular-nums` on the meeting `.time` keeps `--:--:--` and real times the same width.

### Pillar 5: Spacing (4/4)
- No spacing change. Untimed rows keep `margin: 0.5rem 0` (`web.py:41`). The placeholder fills the time column, so mixed timed and untimed rows stay aligned.

### Pillar 6: Experience Design (3/4)
- PASS: untimed utterances get no `id` and no `data-seconds` (`render_meeting`), so no broken `#t-` anchors and no false `data-seconds="0"`. The old code would have crashed on `int(None)`.
- PASS: an untimed hit links to `/meetings/<id>` without a fragment (`meeting_href`), so the link never points to an anchor that does not exist.
- WARNING: the untimed hit gives no position on the target page (fix 1). The user loses the "jump to the match" behavior that timed hits have.
- NOTE: `scroll-margin-top` and anchor highlighting do nothing for untimed rows. This is expected, but the page gives no sign that the match is somewhere below.

---

## Files Audited
- src/mnv/web.py (diff and page styles)
- src/mnv/search.py (UNKNOWN_SPEAKER, NO_TIME, format_time)
- .planning/phases/35-readers/35-01-SUMMARY.md to 35-08-SUMMARY.md, and the plans
- .planning/phases/35-readers/ui-check/35-search-unknown-time.png
- .planning/phases/35-readers/ui-check/35-meeting-untimed.png
