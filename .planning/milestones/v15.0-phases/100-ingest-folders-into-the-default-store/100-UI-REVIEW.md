# Phase 100 — UI review

**Audited** 2026-12-30
**Baseline** Six general design criteria. The phase has no UI specification.
**Screenshots** Separate browser check by the worker. This review uses source code.
**Interaction captures** Off for this audit.

The change affects the store used by both pages. The HTML and CSS stayed the same. The warnings below concern existing presentation. No blocker emerged from source review.

## Pillar scores

| Pillar | Score | Finding |
|---|---:|---|
| Copywriting | 3/4 | The query limit names the parameter instead of the field. |
| Visuals | 3/4 | A long title can exceed the search column. |
| Color | 3/4 | Four literal colors style timestamps and the cited line. |
| Typography | 3/4 | Search and transcript pages use different font stacks. |
| Spacing | 3/4 | The inline search controls can wrap separately. |
| Experience design | 3/4 | The form gives no page-level progress feedback. |

**Overall** 18/24

## Top three fixes

1. **Warning** Apply `overflow-wrap: anywhere` to search titles. This keeps long file names inside the results column.
2. **Warning** Replace `q` with “Search text” in the length error. This identifies the field users can edit.
3. **Warning** Group the search field and button with a wrapping layout. Use a consistent gap when they move onto separate lines.

## Detailed findings

### Copywriting

`src/mnv/web.py:189–193` labels the search field and button clearly. The empty state at line 30 is direct. The limit message in `src/mnv/api.py:31` exposes the internal parameter name.

### Visuals

The heading leads each page. Result titles link to transcripts and the cited line has an outline. The transcript wraps long strings at `src/mnv/web.py:42`. The search styles at lines 145–152 lack that rule. A title can fall back to the meeting ID in `src/mnv/api.py:77`.

### Color

`src/mnv/web.py:46–47,150` uses one yellow highlight, one dark outline and two different timestamp grays. The outline distinguishes the target without relying on color alone. Shared timestamp styling would keep the two views consistent.

### Typography

`src/mnv/web.py:38,47–48,146–151` uses system UI for transcripts and generic sans-serif for search. Both rely on browser font sizes. Speakers use bold in transcripts and regular weight in results. A common font stack would reduce the change between views.

### Spacing

Both pages use a 2rem vertical margin and 1rem horizontal padding. Transcript rows use 0.5rem spacing and results use 1rem. The inline form at `src/mnv/web.py:190–194` has no row gap when the 20rem field wraps.

### Experience design

`src/mnv/web.py:205–232` handles empty queries, no matches, invalid input and unavailable stores. The native GET form relies on browser feedback during loading. The read-only flow needs no destructive confirmation. The store selector reaches both routes through `src/mnv/api.py:146–173`.

## Files audited

- `src/mnv/web.py`, `src/mnv/api.py`, `src/mnv/find.py`, `src/mnv/ingest.py`, `src/mnv/store.py`
- `100-01-PLAN.md` and `100-01-SUMMARY.md` in this phase
- `openspec/changes/one-store/design.md`, `openspec/changes/one-store/specs/store/spec.md`, `openspec/specs/web/spec.md`
