---
phase: 104-cite-the-matching-passage
fixed_at: 2026-12-29T20:53:19.336Z
review_path: .planning/phases/104-cite-the-matching-passage/104-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 104 review fixes

## Bilingual search pagination

Commit `5c96702a` fixes the loss of a search hit and its cursor under the shared response limit. The fallback shortens the surrounding text before the citation. It keeps the original and translated fields together.

The new HTTP test failed with `KeyError: 'next_cursor'` before the fix. It now checks the 2,000-character limit, both copies of the citation and the next page. All 10 HTTP limit tests passed.
