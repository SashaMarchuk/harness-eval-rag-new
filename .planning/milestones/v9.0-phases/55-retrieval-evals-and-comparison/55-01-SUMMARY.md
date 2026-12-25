---
phase: 55-retrieval-evals-and-comparison
plan: "01"
subsystem: retrieval
---

# Retrieval command and scoring

Commit 9cd5087 added the staged CLI and offline scoring. The smoke test and legacy evaluator passed (18 tests). The staged tests passed (29 tests). The combined retrieval and find run passed (74 tests). Coverage includes line errors, both configuration placements, dry runs, exclusions, rank arithmetic and rebuilding with a smaller window. See EVAL-001, EVAL-002 and EVAL-003.
