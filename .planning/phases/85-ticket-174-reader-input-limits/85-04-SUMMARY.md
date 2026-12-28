---
phase: 85-ticket-174-reader-input-limits
plan: "04"
requirements-completed: [SEC-001]
---

# Phase 85, plan 04

The regression reproduced the raw line refusal in ingest. Parsing and routing now share reader selection. The generated transcript passed ingest, add, sync and cached routing as a JSON file. The index test used the same bytes with a .txt suffix under IDX-001.

The focused suite passed 38 tests. The full offline suite passed 3,845 tests with one expected failure and five deselected model tests. Ruff and strict OpenSpec validation passed all checks.
