---
phase: 62-vector-store-audit
reviewed: 2026-12-26T13:05:32Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - bench/candidates/store/common.py
  - bench/candidates/store/current.py
  - bench/candidates/store/faiss.py
  - bench/candidates/store/lancedb.py
  - bench/candidates/store/usearch.py
  - bench/results/store/current.json
  - bench/results/store/faiss.json
  - bench/results/store/lancedb.json
  - bench/results/store/usearch.json
  - bench/test_store.py
  - docs/audit/store.md
findings:
  critical: 0
  warning: 2
  info: 0
  total: 2
  necessity: 0
status: fixed
---

# Phase 62 vector store review

## Summary

All four reports contain the same 240 gold question IDs and identical quality results. I recomputed all three comparisons and matched the published output. The recorded costs support the ranking. The query paths differ in how they validate the embedder. The saved results contain scores only, so they cannot establish ordered span parity.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01 — WARNING — Native queries skip a metadata check

**File** `bench/candidates/store/common.py:57-59`

**Issue** DuckDB calls `check_store_embedder` before opening the embedder in `src/mnv/find.py:428-439`. This reads stored metadata even for local models (`src/mnv/semantic.py:124`). Native queries skip this read. The measured latency difference therefore includes work outside vector search. Its contribution to the observed speedup is unknown.

**Fix** Run the same check before opening the native embedder. Repeat the timed runs and update the comparisons.

**Resolved** The shared query path now checks metadata before opening the embedder. A regression test rejects a mismatch before opening. Four fresh measurements and three comparisons support keeping DuckDB.

### WR-02 — WARNING — The runner treats a helper as a candidate

**File** `bench/candidates/store/common.py:1-8`

**Issue** Running `bench/run.py --area store --candidate common` passes the file check in `bench/run.py:30-40`. The helper lacks a `PACKAGES` declaration, so the runner raises `StopIteration`. Adding that declaration alone would expose the imported DuckDB adapter under a second name.

**Fix** Move the shared module outside the candidate directory and update its imports. The runner can then reject this name through its existing unknown-candidate check.

**Resolved** Moved the helper to `bench/store_common.py` and updated all imports. The regression test confirms that the runner reports an unknown candidate.
