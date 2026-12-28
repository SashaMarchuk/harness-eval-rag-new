---
phase: 80-translator-choice
plan: "01"
subsystem: benchmark
status: complete
tags: [translation, marian, flores, chrf]
requires: []
provides: [translation benchmark, checked inputs, offline replay]
affects: [80-02]
tech-stack:
  added: []
  patterns: [temporary uv dependencies, candidate subprocesses]
key-files:
  created:
    - bench/translation.py
    - bench/translation_data.py
    - bench/translation_inputs.json
    - tests/eval/translation/cases.json
    - tests/test_translation_bench.py
  modified: []
key-decisions:
  - Use pinned Parquet devtest data and Marian workers with fixed CPU settings.
requirements-completed: []
duration: 6min
completed: 2026-12-28
plan_head_before: d0f23ae6a11824a1d8dacfb19e3ffeaec2e66696
plan_head_after: 5bf64209e32f57c64577e470ee314145440721a8
commits: 6
actuals:
  tokens: 7888
  tasks: 3
  commits: 6
---

# Phase 80 Plan 01 — Translation benchmark

The benchmark checks the manifest and cache, runs isolated Marian workers and stages their JSON results. Offline replay covers the same scoring and output path.

## Tasks

1. Recorded replay, protected spans and JSON output in `819e9a0`.
2. Input tests in `a85c44f`, pinned artifacts in `9b7d2f0` and verification in `a9a94cd`.
3. Dispatch tests in `8306d15` and worker execution in `5bf6420`.

## Verification

- `uv run --offline pytest tests/test_translation_bench.py -k replay_run` passed one test.
- `uv run --offline pytest tests/test_translation_bench.py -k inputs` passed eight tests.
- `uv run --offline pytest tests/test_translation_bench.py` passed 23 tests.
- `uv run --offline ruff check .` passed.
- Live measurement belongs to plan 02. Both plans share TRN-002.

## TDD Gate Compliance

- RED evidence passed for `test_inputs_missing_row`. The test failed because alignment alone accepted 1011 rows. GREEN added the full devtest count check.
- RED evidence passed for `test_dispatch_incomplete`. The test failed because dispatch accepted a missing result. GREEN added staged result validation.
- Ruff organized imports and replaced shared mutable test values. Both tests passed in the final suite.

## Deviations from Plan

The orchestrator handled registry checks, licensing, manifest preparation and shared planning updates. The worker removes the script directory from its import path to avoid shadowing the installed packaging library.

## Self-Check: PASSED

All five files are tracked and all six task commits are ancestors of the plan head.
