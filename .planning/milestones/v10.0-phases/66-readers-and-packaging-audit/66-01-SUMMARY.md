---
phase: 66-readers-and-packaging-audit
plan: "01"
subsystem: readers
tags: [benchmark, webvtt, srt]
requires: [BEN-001, BEN-003]
provides: [reader audit]
affects: [BEN-004]
tech-stack:
  added: []
  patterns: [scoped parser substitution, offline table reconciliation]
key-files:
  created: [bench/readers.py, bench/readers_report.py, bench/test_readers.py, bench/candidates/readers/, tests/fixtures/exports/, bench/results/readers/, docs/audit/readers.md]
  modified: []
key-decisions:
  - Use Webex as the fifth export source.
  - Keep timings outside the replayed verdicts.
requirements-completed: [BEN-004]
duration: 6min
completed: 2026-12-26
status: complete
commits: 4
plan_head_before: a2b47caabedcc894f508d56b4cdc27d689a06955
plan_head_after: 54289853444bffc54afda5ee633c36e984cd1aa1
actuals:
  tokens: 36442
  tasks: 3
  commits: 4
---

# Phase 66 Plan 01: Readers audit

The current reader matched four of five exports. The Teams cue started at 0.250 seconds and the reader returned zero. Each alternative matched its supported files. All four runs returned the same retrieval scores across 240 questions.

## Evidence

- 6f90448 added the Zoom tracer. The focused test initially failed on a missing module. Nine tests passed after implementation.
- 356a869 added the other exports, adapters and results. `uv run pytest bench/test_readers.py bench/test_run.py -x` passed 16 tests.
- 5428985 added the report and reconciliation. `uv run pytest bench/test_readers.py -x` passed 14 tests. Ruff passed on all reader code.
- The [manifest](../../../bench/results/readers/manifest.json) records the exact runner commands. Each alternative used the current parser for 32 unsupported benchmark files. The report lists unsupported export combinations.
- The committed replay matched byte for byte.

```sh
uv run --with webvtt-py==0.5.1 --with pysrt==1.1.2 --with srt==3.5.3 python bench/readers.py --check | cmp - bench/results/readers/comparison.json
```

## Deviations

The initial alternative runs failed to resolve package metadata with version pins in the distribution names. The adapter maps now use plain distribution names. The commands retain the pins. All three reruns passed.

The measured commit count includes one concurrent packaging commit. The orchestrator owns the shared planning files and final phase gate.

## Self-Check: PASSED

The reader files exist and all three reader commits appear in the branch history.
