---
phase: 55-retrieval-evals-and-comparison
plan: "03"
subsystem: retrieval
---

# Gold fixture and retrieval gate

The fixture commit 987122f preceded the measurement commit a151135. The OpenSpec owner recorded the derived values in 6b6ec45. Commit 409ccd9 added the live assertions, boundary checks and README examples. The default CI command collected the live retrieval gate. All five gate cases passed. The full offline suite passed with 2548 tests and five model tests deselected. Ruff and strict validation passed. See 55-VALIDATION.md for the measurements and scenario checks. The OpenSpec owner retains the group 2 checkboxes. EVAL-007 remains open for phase 56.
