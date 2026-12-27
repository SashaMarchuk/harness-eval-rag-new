---
phase: 71-doctor
plan: "01"
subsystem: cli
tags: [doctor, diagnostics, offline, mcp]
requires: []
provides: [Doctor command]
affects: [cli]
actuals:
  tokens: 5200
  tasks: 3
  commits: 5
commits: 5
plan_head_before: 36ceb9a3004cf1de19df75421362ad373b834d38
plan_head_after: 22a6575bc5853b9ffb03dfe329e28671b7dfb002
tech-stack:
  added: []
  patterns: [shared configuration validation, guarded store readers, bounded provider probes]
key-files:
  created: [src/mnv/doctor.py, tests/test_cli_doctor.py]
  modified: [src/mnv/cli.py, README.md]
key-decisions:
  - "Group remote probes by normalized endpoint and credential variable."
patterns-established:
  - "Use synthetic requests and offline transport replay for provider checks."
requirements-completed: [ONB-002]
duration: 7min
completed: 2026-12-27
status: complete
---

# Phase 71 Plan 01: Doctor Summary

The Doctor command diagnoses a local installation and tests configured providers with synthetic inputs.

## Performance

- Start: 2026-12-27 02:47 UTC
- Duration: 7 minutes
- Tasks: 3
- Files: 4

## Accomplishments

- Reused configuration validation and diagnostics for both commands.
- Checked the data directory, guarded store readers, local cache and registered MCP tools.
- Added local executable lookup and remote probes with retries disabled.
- Documented usage and tested invalid arguments.

## Task Commits

1. Local checks: `fc0ba7d` (tests), `abc193c` (implementation).
2. Provider checks: `ee76d60` (tests), `4cce5ac` (implementation).
3. Usage errors and README: `22a6575`.

## Files Created/Modified

- `src/mnv/doctor.py` implements the checks and prints the results.
- `src/mnv/cli.py` registers the command and shares validation.
- `tests/test_cli_doctor.py` tests the CLI and HTTP boundary.
- `README.md` explains the output and common fixes.

## Decisions Made

The first role for each endpoint and credential pair supplies the probe operation. The manual run used an empty local cache because the run folder had no model cache instructions.

## Verification

- `uv run pytest tests/test_cli_doctor.py tests/test_cli_config.py` passed 111 tests.
- `uv run ruff check src/mnv/cli.py src/mnv/doctor.py tests/test_cli_doctor.py` passed.
- `git diff 36ceb9a..HEAD --check` passed.
- The phase orchestrator owns the repository gates and shared planning updates.

### Installed CLI

- `mnv ingest sample.txt --embedder hash` created a synthetic store.
- `mnv doctor --offline` exited 0. The absent optional directory and empty cache produced warnings. Configuration, store and MCP passed.
- `mnv --config test.yaml doctor` exited 1 for the unknown key. The fix named `models.embed.typo`.
- The same command exited 1 for a closed loopback port. The summarize fix named the URL. The synthetic credential was absent from both streams.
- All three Doctor runs had empty stderr.

## TDD Gate Compliance

- RED: `test_healthy_offline` rejected the parser error on stderr. `test_unreachable_provider` found the missing provider status. Both reports passed the GSD evidence classifier.
- GREEN: Local checks passed 101 focused tests and provider checks passed 109.
- REFACTOR: Shared diagnostic formatting and validation between both commands. The final focused run passed.

## Deviations from Plan

None.

## Issues Encountered

The first hash test used a scalar instead of the required provider mapping. The corrected test used `{type: hash}`.

## User Setup Required

None.

## Next Phase Readiness

The phase orchestrator can reconcile the plan and record the repository gates.

## Self-Check: PASSED

All four deliverables exist. All five task commits are ancestors of the current head.
