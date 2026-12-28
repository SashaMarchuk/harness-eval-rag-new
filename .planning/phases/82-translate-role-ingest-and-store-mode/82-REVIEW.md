---
phase: 82-translate-role-ingest-and-store-mode
reviewed: 2026-12-28T16:39:36Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - README.md
  - bench/language_detection.py
  - docs/audit/translation.md
  - openspec/changes/translate-to-english/design.md
  - openspec/changes/translate-to-english/specs/translation/spec.md
  - src/mnv/local_translation.py
  - src/mnv/store.py
  - src/mnv/translation.py
  - tests/test_translation_bench.py
  - tests/test_translation_groups.py
  - tests/test_translation_ingest.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 82 code review

## Summary

The review covered plan 05 from the planning commit through the execution commit. Both operator cases reproduce by tracing the execution code. Cache accounting also skips progress reports.

## Resolved findings

### CR-01 — BLOCKER — Repeated requests use stale cache misses

**File:** `src/mnv/translation.py:188-209`

**Issue:** Two identical Spanish utterances both miss before either reply is saved. The explicit provider receives two requests. Different replies then produce conflicting records under one key. The replay reader rejects those records at `src/mnv/role_chat.py:73`. Local jobs also repeat work and can overwrite the same entry.

**Fix:** Resolve each explicit request immediately after lookup. For local batches, group misses by cache path and apply the completed reply to each occurrence. Test repeated input with different fake replies, recording, replay and progress.

### CR-02 — BLOCKER — Padding hides a completed reply

**File:** `src/mnv/local_translation.py:82-88`

**Issue:** At the output limit, the row ending in 254 pads fails the same final-token check as the row without an end token. The adapter discards both outputs even though the first completed at position two.

**Fix:** Check for the end token within the generated portion of each row. Keep the limit and disabled forced end token. Test the mixed batch with a fake generator.

### CR-03 — BLOCKER — Cache hits skip progress boundaries

**File:** `src/mnv/translation.py:157-164,197`

**Issue:** A group with 200 cached utterances makes one progress call. Only the 200 line appears because the comparison checks whether any boundary was crossed. The cache scan has no model batch that would justify skipping the 100 line. See TRN-007.

**Fix:** Advance progress after each cache hit using the remaining group count. Keep one update per generated batch. Test a fully cached group spanning two boundaries.

## Follow-up review

All three fixes passed review. The new offline tests reproduced the defects before the fixes. The explicit provider now returns one reply for two identical utterances. Recording writes one entry and replay restores both rows. Local translation shares a result across matching cache paths and counts each occurrence.

The mixed batch retained the padded completion and rejected the exhausted row. A second ingest of 201 cached utterances reported 100 and 200 completions with 101 and 1 left. All 67 focused tests passed.
