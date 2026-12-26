---
phase: 60-chunking-audit
reviewed: 2026-12-26T13:17:59.819Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - bench/chunking_common.py
  - bench/candidates/chunking/current.py
  - bench/candidates/chunking/fixed.py
  - bench/candidates/chunking/semantic.py
  - bench/candidates/chunking/sentence.py
  - bench/test_chunking_audit.py
  - bench/results/chunking/current.json
  - bench/results/chunking/fixed.json
  - bench/results/chunking/semantic.json
  - bench/results/chunking/sentence.json
  - docs/audit/chunking.md
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 60 chunking audit code review

## Summary

The current, fixed and semantic reports match across all 240 question rows. The fixes preserve the documented model2vec selection. No findings remain open.

The follow-up review reproduced all three comparisons. Fixed and semantic qualified on the original build times. The audit records the timing reversal on repeat.

The fixed rerun matched every quality field. It took 1.8075 seconds to build. Median and 95th percentile query times were 101.62 and 176.83 ms. Peak resident memory was 260816896 bytes. Index and extra package sizes matched exactly.

## Narrative Findings (AI reviewer)

## Resolved findings

### CR-01 — Semantic grouping ignored the configured embedder

The semantic adapter now passes its resolved role to `get_embedder` and retains offline loading. The boundary test removes the environment override, selects hash and rejects any model2vec load.

### Shared helper exposed as a candidate

All three alternatives import the unchanged helper from `bench/chunking_common.py`. The runner now rejects `common` before reading package declarations. A regression test checks the error and exit code.

---

_Reviewer: gsd-code-reviewer_
