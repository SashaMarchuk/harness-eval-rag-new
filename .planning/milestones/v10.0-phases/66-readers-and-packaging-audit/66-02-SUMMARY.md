---
phase: 66-readers-and-packaging-audit
plan: "02"
subsystem: packaging
tags: [benchmark, uv, pipx, pex]
requires: [BEN-001, BEN-003]
provides: [packaging audit]
affects: [BEN-004]
tech-stack:
  added: []
  patterns: [isolated installs, offline table reconciliation]
key-files:
  created: [bench/packaging.py, bench/packaging_report.py, bench/test_packaging.py, bench/candidates/packaging/, bench/results/packaging/, docs/audit/packaging.md]
  modified: []
key-decisions:
  - Count downloaded wheel payloads separately from installed bytes.
  - Measure Linux in Docker on the arm64 Mac.
requirements-completed: [BEN-004]
completed: 2026-12-26
status: complete
plan_head_before: a2b47caabedcc894f508d56b4cdc27d689a06955
plan_head_after: ff3bc5b
---

# Phase 66 Plan 02 — Packaging audit

All eight installations produced the expected first ranked hit. Windows had no available runner.
All four runtimes returned equal query scores for the 240 gold questions.

## Evidence

- The [packaging report](../../../docs/audit/packaging.md) includes commands, platform records and limitations.
- The [runner manifest](../../../bench/results/packaging/manifest.json) maps each runtime to its command.
- The baseline uses a disposable lock with local wheel URLs. The script preserves hashes and versions.
- PEX counts the archive and cache. Some downloads overlapped, so elapsed times reflect shared bandwidth.
- The first offline suite run had one macOS access-control failure. The system displayed an account ID instead of the user name. The isolated rerun passed.

## Phase checks

- The reader replay matched the committed comparison byte for byte.
- `uv run pytest bench/test_readers.py bench/test_packaging.py -x` passed 22 tests.
- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run pytest tests bench -q` passed 2,706 tests. The default filter deselected five model tests.
- `uv run ruff check .` passed after temporary packaging files were removed.
- `openspec validate --all --strict` passed all 23 checks.
- `git diff --check` passed. The comparison with the planning commit showed no changes to application code or project dependencies.
