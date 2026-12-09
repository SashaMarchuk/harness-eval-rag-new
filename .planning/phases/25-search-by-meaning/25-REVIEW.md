---
phase: 25-search-by-meaning
depth: standard
files_reviewed: 3
files_reviewed_list: [src/mnv/cli.py, src/mnv/semantic.py, tests/test_cli_semantic.py]
findings: {critical: 0, warning: 1, info: 0, total: 1}
status: clean
---

# Phase 25 code review

Reviewed argument validation, read-only store access, backend selection, all three projections, raw-score ordering, the global limit, terminal rendering, and coverage against SEM-001.

## W1 — Unicode separators split result lines

The semantic formatter preserves U+2028 and U+2029 in transcript-derived fields. Consumers using Python's splitlines() then read nine lines for three meetings in the extended control-character regression. Replace these separators with spaces in semantic result fields.

**Disposition.** Fixed in the semantic CLI formatter and covered by the extended regression test. Re-review confirmed the formatter handles IDs, labels, and previews while preserving field delimiters and preview length. No findings remain open.

**Gates.** All 18 semantic CLI tests passed. The full default suite passed 545 tests with two opt-in model tests deselected. Ruff passed.
