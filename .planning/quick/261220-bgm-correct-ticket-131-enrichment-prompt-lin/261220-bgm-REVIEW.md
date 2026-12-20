---
phase: 261220-bgm
reviewed: 2026-12-20T00:31:30Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/mnv/enrich.py
  - src/mnv/enrich_store.py
  - tests/test_enrich_cli.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Ticket 131 code review

## Summary

The review found one ENR-001 blocker at `ae9c3c0`. Commit `7f7ec0f` resolves it. Final open counts are zero blockers, warnings and info findings. The review covered prompt assembly, window construction, the format-2 store, cache lookup and publication compatibility, and the offline CLI regression.

## Narrative Findings (AI reviewer)

### CR-01 — Processing window members in source order truncates timed speech

**Original classification:** BLOCKER
**Disposition:** Resolved and independently verified at `7f7ec0f`.
**Original file:** `src/mnv/enrich_store.py:44-49`, `src/mnv/enrich_store.py:60-74` at `ae9c3c0`

The original reader appended window members in utterance-position order and consumed the window's character budget in that order. The writer assigns positions before it sorts fully timed utterances by start time (`src/mnv/layers.py:171-175`). When one window contained fragments of two out-of-order utterances, the later fragment could consume characters belonging to the earlier one. The prompt could silently lose words or include text from another window.

I reproduced the failure with the production store writer and the hash embedder in an in-memory DuckDB store. Position 1 contained words `l0` through `l49` at 20 seconds. Position 2 contained `e0` through `e829` at 10 seconds, with the same speaker. With a 50-token window, zero overlap and a six-window segment cap, the fourth segment's stored windows included `e792` through `e796`. Its prompt line ended with `e790 e791 e7`.

**Fix:** Assemble each window's member list in the writer's record order. For a fully timed meeting, sort by start time with source position as the tie breaker. For a partially timed meeting, retain source order. Preserve source position as the citation label and preserve the existing order for legacy cache identities. Add an offline regression that compares prompt fragments with stored windows for out-of-order timed input.

**Verification:** I reran the original in-memory reproduction at `7f7ec0f`. All four segments matched the exact expected fragment text and source labels. The reader retains the original order of owned utterances for legacy cache identities. The four focused offline CLI cases passed, covering reversed timestamps, equal timestamps and a missing timestamp in either position. Each case checks a shared window and a spanning utterance, then compares every captured segment data line with text from the store. The fix commit changes only the reader and its CLI regression.
