# Phase 99 — UI Review

**Audited** 2026-12-30
**Baseline** Six general design criteria. The phase has no UI specification.
**Screenshots** Code review only. This audit had no task server. The worker runs the browser check separately.
**Interaction captures** off

## Pillar scores

| Pillar | Score | Finding |
|---|---|---|
| Copywriting | 3/4 | The limit message uses the field's internal name. |
| Visuals | 3/4 | The meeting highlight is distinct. Search metadata shares the link's size. |
| Color | 3/4 | Three fixed colors assume a light background. |
| Typography | 3/4 | The two pages use different font families and time alignment. |
| Spacing | 3/4 | The form lacks a row gap when controls wrap. |
| Experience design | 3/4 | The form handles errors but only shows the limit after submission. |

**Overall** 18/24. Six warnings. No blocking defect found in source.

## Top three recommendations

1. Show the limit beside the field before submission. This helps users shorten a long query before the page clears it. Keep the approved error text.
2. Use a wrapping form layout with a gap. This keeps the button clear of the input on narrow screens.
3. Use tabular numerals for search times. This makes citations easier to scan across results.

## Detailed findings

### Copywriting

The label and button both say “Search” (web.py lines 191–193). The empty state gives a direct answer (line 30). The limit message uses `q` (api.py line 31), which the form never displays as a label. An advance hint could connect the limit to the search field.

### Visuals

The heading leads into a numbered list with underlined title links (web.py lines 162–166 and 181–193). Speaker and time sit inline with the title. Only the link and time color distinguish these elements. The meeting view gives the selected utterance both a background and an outline (line 46).

### Color

The inline styles use three fixed colors across four declarations (web.py lines 46–47 and 150). The two gray timestamp colors contrast with white. The yellow highlight appears only at the target. A shared timestamp color would make the two pages more consistent.

### Typography

The pages rely on browser font sizes. The meeting view uses system fonts and bold speakers (web.py lines 38–48). Search uses generic sans-serif and regular speakers (lines 145–151). Only the meeting view requests tabular numerals.

### Spacing

Both pages use a 2rem outer margin and 1rem horizontal padding (web.py lines 40–41 and 146). The input caps its width at 100% (line 147). The form uses spaces between controls (lines 190–194), leaving vertical separation to default line height on wrap.

### Experience design

Native form submission and fragment links support keyboard use (web.py lines 78–84 and 190–193). The handlers cover blank, empty, unavailable and missing states (lines 207–232). The server clears an oversized query as directed. There is no progress indicator during navigation. The browser handles loading for these read-only actions.

## Files audited

- `src/mnv/web.py` and `src/mnv/api.py`
- `openspec/specs/web/spec.md`
- Phase 99 context, four plans and four execution summaries

## Browser recheck after store selection changed

The unattended phase review reused the six scores above. A separate Playwright check used the three sample meetings and a custom index directory. Both search and meeting pages opened the configured store.

- The billing search matched [the committed screenshot](../../../docs/ui-230-search.png) byte for byte at 1440 × 900. Clicking Weekly sync highlighted Anna’s opening at 00:00:05.
- The status search showed the incident retrospective, product review and weekly sync in the same order as the API and command line. The citation times matched.
- The search page fit at 375 and 768 pixels. The button wrapped below the field on mobile.
- A 4,000-character search returned results. The longer Unicode query cleared the field and displayed the limit message. No results appeared.

## Browser recheck after legacy index exclusion

The unattended review reused the existing scores. I ran `mnv index data` with the hash embedder, a configured `notes` directory and a legacy `index.json` among the sample files. The command reported three meetings and three windows in `notes/layers.duckdb`.

Playwright submitted searches through the form on the local `mnv serve` page. The billing search matched [the committed screenshot](../../../docs/ui-230-search.png) byte for byte at 1440 × 900. The status search matched the API and `mnv find`. Each link highlighted the cited utterance.

| Meeting | Speaker | Time |
|---|---|---|
| Incident retrospective | Priya | 00:00:04 |
| Product review | Lena | 00:00:03 |
| Weekly sync | Anna | 00:00:05 |

The results fit at 375 and 768 pixels without horizontal scrolling. The 4,000-character query returned results. At 4,001 Unicode characters the page returned HTTP 400, cleared the input and showed the limit message without results.
