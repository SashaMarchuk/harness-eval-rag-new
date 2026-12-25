---
phase: 55-retrieval-evals-and-comparison
plan: "02"
subsystem: retrieval
---

# Configuration comparison

Commit cbccfa2 added comparison and an opt-in explicit index check in the configuration loader. The comparison tests passed (12 tests). The combined comparison, retrieval and legacy evaluation run passed (59 tests, 2 model tests deselected). The tests checked both store orders, two offline embedders, redaction, dry runs and the difference against separate runs. See EVAL-002 and EVAL-007.
