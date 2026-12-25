---
phase: 51-ticket-105-duplicate-links-after-google-doc-title-changes-to
plan: "01"
status: complete
subsystem: sources
tags: [drive, sqlite, duplicates]
requires: []
provides: [Drive export metadata for routing and retained dates]
affects: [sync, routing, build]
commits: 4
plan_head_before: 838485918190a9b752634b977de1949ced116d3a
plan_head_after: 42363e1e8f845ea49514beea80c5324350916a12
tech-stack:
  added: []
  patterns: [Optional SQLite table keyed by source and file ID]
key-files:
  created: []
  modified: [src/mnv/manifest.py, src/mnv/sources.py, src/mnv/routing.py, src/mnv/build.py, tests/test_gdrive.py]
requirements-completed: [SRC-008, COL-004, COL-005, COL-006, STO-001]
---

# Phase 51 execution summary

## Task 1 — Drive export classification

The baseline regression in `9af864f` failed in both cache states. The retained Doc acquired a detection date of 2026-11-03. The peer then linked to the Doc. Both had been unlinked on the first build.

Commit `045ccaa` records the MIME classification in the file transaction, including unchanged syncs. Routing and retained builds read it by source and file ID. The stored display date and the duplicate detector remain unchanged.

## Task 2 — Compatibility controls

Commit `0a9b812` added positive filename and header controls and an older manifest fixture. Commit `42363e1` moved the legacy check to the undated case so a header cannot mask a fallback error. The test reopens the old manifest and checks that an unchanged sync supplies the missing metadata.

## Checks

- `uv run pytest tests/test_gdrive.py -k p9` reproduced two failures on the baseline. Both passed after the fix. The final selection passed all five cases.
- The focused plan selection passed 395 tests in 57.81 seconds. The strengthened legacy case also passed in the final five-case run.
- `uv sync --locked` and `uv run ruff check .` passed.
- `uv run pytest` passed 2,232 tests in 240.56 seconds. The default selector excluded five model tests.

## Compatibility

The DuckDB layout and manifest version are unchanged. Older rows use the previous suffix checks until a successful Drive sync records the file type. An already ambiguous title cannot identify a Google Doc on its own.

## Self-Check: PASSED

All four task commits and the five planned code and test files are present.

## Corrective execution for the legacy upgrade

The linked legacy fixture reproduced the lost date on the first unchanged sync. The first Drive observation now records the previous content digest. The build checks that digest against the stored transcript before using a legacy .txt name. The regression also checks a changed revision across two builds.

A second fixture reproduced a build error with the earlier export table. Opening that layout now adds the nullable digest column while keeping existing classifications.

All eight P9 rename and upgrade cases passed. The focused selection passed 398 tests. The full offline suite passed 2,235 tests with five model tests deselected. Ruff and the whitespace check passed.
