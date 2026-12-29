# Phase 93 — UI Review

**Audited** 2026-12-29  
**Baseline** Six general design criteria. No phase UI specification.  
**Screenshots** Code review only. The worker handles browser checks separately.  
**Interaction captures** off

## Pillar scores

| Pillar | Score | Finding |
|---|---:|---|
| Copywriting | 3/4 | The label and button repeat the same word. |
| Visuals | 3/4 | The list shows rank, but repeated titles look alike. |
| Color | 3/4 | The target highlight uses fixed colors. |
| Typography | 3/4 | Speaker emphasis differs between pages. |
| Spacing | 3/4 | Search results lack the reader's long-word wrapping. |
| Experience design | 3/4 | The form gives no in-page feedback while waiting. |

**Overall** 18/24. All warnings concern existing presentation. The review found no blocker in the ranking change.

## Top three fixes for separate tickets

1. Allow long result text to wrap on narrow screens.
2. Give result links distinct names when titles repeat.
3. Show progress while a slow search runs.

## Detailed findings

### Copywriting (3/4)

**WARNING** The heading names the task. Both controls say “Search” (web.py:185–191). A label such as “Question” would identify the input. The empty state gives a direct answer (web.py:28).

### Visuals (3/4)

**WARNING** The ordered list makes rank visible. Each link uses only the title (web.py:153–164, 177–179). Two passages from one meeting can have identical link names. Include the time in the link name.

### Color (3/4)

**WARNING** Search uses one fixed timestamp color. The reader uses three fixed colors for time, highlight and outline (web.py:44–45, 148). The highlight sets a background without a matching foreground. Pair them for consistent contrast.

### Typography (3/4)

**WARNING** Both pages rely on browser heading and body sizes. The reader adds bold speaker names and tabular times, while search uses regular text for both (web.py:45–46, 143–149). Match the speaker treatment across pages.

### Spacing (3/4)

**WARNING** Both pages use 1rem side padding and 2rem vertical margins. The reader allows long words to wrap (web.py:35–41). Search limits input width but omits that rule for titles and snippets (web.py:143–149). Long identifiers could overflow.

### Experience design (3/4)

**WARNING** The native GET form retains the query and handles blank, empty and unavailable states (web.py:188–213). It has no pending state during a slow request.

The current configuration uses convex fusion (config.py:335–336). The store search orders hits in find.py:309–323. The API preserves that order (api.py:175–200), and the page renders the list directly (web.py:177–179). The rank change can move a result without changing its meeting link.

## Files audited

- src/mnv/web.py
- src/mnv/api.py
- src/mnv/find.py
- src/mnv/config.py
- Phase 93 plans and summaries
