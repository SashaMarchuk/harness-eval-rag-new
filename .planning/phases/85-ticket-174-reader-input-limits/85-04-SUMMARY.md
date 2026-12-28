---
phase: 85-ticket-174-reader-input-limits
plan: "04"
requirements-completed: [SEC-001]
---

# Phase 85, plan 04

The regression reproduced the raw line refusal in ingest. Parsing and routing now share reader selection. The generated transcript passed ingest, add, sync and cached routing as a JSON file.

The corrective run reproduced the index discovery failure with only `src/file.json` present. Adding `.json` to the default index suffixes let the same file pass through `mnv index src`. The test checks the saved index for the last segment.

The focused suite passed 38 tests. The full offline suite passed 3,845 tests with one expected failure and five deselected model tests. Ruff and strict OpenSpec validation passed all checks.
