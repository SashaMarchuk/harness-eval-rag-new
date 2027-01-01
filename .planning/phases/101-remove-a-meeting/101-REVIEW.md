---
phase: 101-remove-a-meeting
reviewed: 2026-12-29T20:20:47Z
depth: standard
files_reviewed: 22
files_reviewed_list:
  - src/mnv/build.py
  - src/mnv/cli.py
  - src/mnv/enrich.py
  - src/mnv/enrich_cache.py
  - src/mnv/manifest.py
  - src/mnv/mcp_query.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/removal_ids.py
  - src/mnv/remove.py
  - src/mnv/remove_cache.py
  - src/mnv/role_chat.py
  - src/mnv/sources.py
  - src/mnv/store.py
  - src/mnv/upload.py
  - tests/test_cli_errors.py
  - tests/test_mcp_query.py
  - tests/test_remove.py
  - tests/test_remove_cache.py
  - tests/test_remove_manifest.py
  - tests/test_remove_readers.py
  - tests/test_remove_stateful.py
  - tests/test_store.py
findings:
  critical: 4
  warning: 1
  info: 0
  total: 5
  necessity: 0
status: resolved
---

# Phase 101: Code Review Report

## Summary

I reviewed the removal changes against STO-004 and IDX-001. Four local probes reproduced false success or data loss using synthetic transcripts and the hash embedder.

## Fixes and re-review

Two automatic review rounds closed all five findings. The second round confirmed all three retry probes and seven targeted tests. No finding remains open.

- CR-01 (interrupted removal) now publishes aliases before removing the requested ID. The overlapping-source regression checks both tables and file bytes.
- CR-02 (local aliases) now selects all matching IDs within the chosen store and lists surviving copies. The requested ID takes precedence in the removal record. Both ID orders pass on repeat.
- CR-03 (user notes) now limits temporary names to sync output and the legacy temporary suffix. The regression checks the preserved content and reported path.
- CR-04 (orphaned rows) now checks the staged and published tables with the same filters, including indirect keys. The injected utterance fails before publication. An unmodified retry succeeds.
- WR-01 (interruption coverage) now exercises manifest publication and the boundary between store swaps. The generated histories took 5.52 seconds.

## Original findings

## Critical Issues

### CR-01: A second call loses an alias after an interrupted swap

**File:** `src/mnv/remove.py:90-106,133-140,179-189`

**Issue:** Sync and build `team/one.txt` in the first collection. Add `team/sub/one.txt` containing `amberpeak`, then sync and build again. Ingest the latter file into the second collection, where its ID is `one`. Remove its assigned ID `one-1de0faa7` without an option. Fail only the second store's replacement. The first store and manifest have already lost the requested ID. The same call now exits 0 and leaves `amberpeak` in the second store. The lookup allows a repeat but supplies no digest to the selector.

**Fix:** Keep the requested source identity available until every related store has published. Publish alias-only stores before stores that carry the requested ID. Test the interruption with different IDs in both stores and check the remaining file bytes. Avoid broadening the selection to unrelated sources that previously used the same ID.

### CR-02: Local removal misses a second ID for the same source

**File:** `src/mnv/remove.py:98-101,158-170`

**Issue:** Repeat the two-file setup from CR-01 and ingest `team/sub/one.txt` into the first collection. Its store now has both `one` and `one-1de0faa7` for that file. Removing `one` with `--store index/first --yes` exits 0 with `amberpeak` still in the selected store. The output identifies the unrelated manifest row `one` and omits the matching alias and cache path.

**Fix:** Match the selected source digest inside the chosen store. Derive the list of surviving copies from the same digest and the requested ID. Keep other stores and manifest rows intact.

### CR-03: The source sweep deletes an unrelated notes file

**File:** `src/mnv/remove_cache.py:106-109`

**Issue:** After sync, place a user file named `.0e7a82eb3874ee5d.txt.notes` beside the cached `0e7a82eb3874ee5d.txt`. Confirmed removal deletes both. The temporary name check accepts every final suffix. The sync writer in `src/mnv/sources.py:165-171` uses a generated temporary suffix.

**Fix:** Restrict the temporary pattern to names used by the writer and the legacy `.tmp` convention. Extend the stale-cache test with an adjacent dot-prefixed notes file and check its bytes and output path.

### CR-04: Readback accepts surviving transcript rows

**File:** `src/mnv/remove.py:186-192`

**Issue:** In a fault probe, the staged copy retained one removed utterance by copying it back from `old.utterances` after filtering. The command exited 0. The published `meetings` table was empty and `utterances` still held `zanzibarquartz`. The readback only inspects meeting IDs in the parent table.

**Fix:** Recheck the affected rows in the published store and manifest. Capture indirect keys before the swap so the check also covers child rows whose parents disappeared. Inject a surviving utterance in a regression test and check the diagnostic.

## Warnings

### WR-01: The history test only interrupts local removal

**File:** `tests/test_remove_stateful.py:214-253`

**Issue:** The generated fault rule always uses `--store`. Its three fault cases exercise a cache unlink and the two sides of a single swap. None reaches manifest publication or the boundary between collection swaps. The separate interruption fixture uses the same ID in both stores and misses CR-01.

**Fix:** Exercise managed removal with a generated fault at the manifest and between stores. Use the existing interruption hooks and a bounded set of histories to retain the runtime limit.
