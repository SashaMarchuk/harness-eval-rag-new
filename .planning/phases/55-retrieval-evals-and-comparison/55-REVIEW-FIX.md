---
phase: 55-retrieval-evals-and-comparison
fixed_at: 2026-12-25 18:41:58 UTC
review_path: .planning/phases/55-retrieval-evals-and-comparison/55-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Retrieval evaluation fixes

All three fixes touch `src/mnv/retrieval_eval.py` and `tests/test_retrieval_eval.py`.

### CR-01: Large grades crash scoring

Gold validation rejects grades above the largest finite float. Scaling both gain sums by the highest grade prevents overflow. Tests cover a 321-digit integer and two grades of 1e308.

### WR-01: Dry runs count probes for local stores

Dry runs inspect the stored backend. A standalone run with no store estimates calls from the configuration. The test checks both cases.

### WR-02: Redaction replaces the entire JSON report

The evaluator redacts sensitive row IDs before serialization. The test parses the report and checks both row IDs.

## Verification

The ticket worktree passed all 51 retrieval tests and Ruff on the two edited files.
