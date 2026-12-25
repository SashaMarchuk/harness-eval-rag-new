---
phase: 55-retrieval-evals-and-comparison
fixed_at: 2026-12-25T20:11:49Z
review_path: .planning/phases/55-retrieval-evals-and-comparison/55-REVIEW.md
iteration: 2
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Retrieval evaluation fixes

### CR-02: Comparison exposes credentials before loading both configurations

Both configuration loads now collect diagnostic values before validation. The evaluator defers the first error until both loads finish and reads gold only after successful validation. Four tests cover both credential owners, an unreadable first configuration and a missing index directory declaration. All 66 retrieval tests passed.

## Previous review

Both fixes touch `src/mnv/retrieval_eval.py` and `tests/test_retrieval_eval.py`.

### CR-01: A long turn can crash segment evaluation

Segment spans now use the first and last utterance positions across their windows. A CLI test ranks segments from one 3,200-word turn.

### WR-01: Dry runs overcount remote calls for long words

The evaluator shares input preparation with `src/mnv/openai_embeddings.py`. Tests check a dropped word and a query that retains one word.

The ticket worktree passed all 78 retrieval evaluation and OpenAI embedding tests.

## Earlier review fixes

### CR-01: Large grades crash scoring

Gold validation rejects grades above the largest finite float. Scaling both gain sums by the highest grade prevents overflow. Tests cover a 321-digit integer and two grades of 1e308.

### WR-01: Dry runs count probes for local stores

Dry runs inspect the stored backend. A standalone run with no store estimates calls from the configuration. The test checks both cases.

### WR-02: Redaction replaces the entire JSON report

The evaluator redacts sensitive row IDs before serialization. The test parses the report and checks both row IDs.

## Verification

The ticket worktree passed all 51 retrieval tests and Ruff on the two edited files.
