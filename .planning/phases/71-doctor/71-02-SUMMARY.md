---
phase: 71-doctor
plan: "02"
subsystem: cli
tags: [doctor, diagnostics, offline]
requires: [71-01]
provides: [Doctor status collision fix]
affects: [cli]
key-files:
  modified: [src/mnv/doctor.py, tests/test_cli_doctor.py]
requirements-completed: [ONB-002, CFG-003]
completed: 2026-12-27
status: complete
---

# Phase 71 Plan 02: Doctor status collisions

Ticket 219 follows the lead decision at 06:22:14 UTC. The classification merge includes the original closed-port findings in the phase verification record.

## Execution

- Task 1 reproduced three failures before the fix. Both closed-port cases and the direct configuration failure now pass. Each provider run returned 1 with empty stderr, the exact provider row and the full endpoint on the next remedy line.
- Task 2 checked fixed labels, variable output, collection details, overlapping URL matches, invalid URLs and offline provider skipping. The renderer masks the variable remedy including URL boundaries before adding the prefix. The shared output guard remains in place for other commands.

## Commit

4e1973a implements both tasks. Revert this commit to undo the code and test changes.

## Checks

- Focused regression selection passed 4 tests.
- Doctor suite passed 44 tests.
- Ruff passed.
- Strict OpenSpec validation passed all 25 items.
- Offline suite passed 2759 tests with 5 deselected and 1 expected failure.
