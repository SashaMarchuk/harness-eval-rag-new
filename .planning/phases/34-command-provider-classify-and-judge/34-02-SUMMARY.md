---
phase: 34-command-provider-classify-and-judge
plan: "02"
subsystem: providers
tags: [command, subprocess, concurrency, diagnostics, configuration]
requires:
  - phase: 34-command-provider-classify-and-judge
    provides: Configured command chat transport and JSON correction from plan 01
provides:
  - Credential-safe diagnostics from failed command processes
  - Verified subprocess defaults, slot limits, timeouts, and cleanup across callers
affects: [command-chat, config-check]
tech-stack:
  added: []
  patterns: [Redaction before stderr truncation, bounded shared semaphore acquisition]
key-files:
  created: []
  modified: [src/mnv/command_provider.py, src/mnv/config.py, src/mnv/role_chat.py, tests/test_command_provider.py, tests/test_cli_config.py]
key-decisions:
  - Apply the role timeout to semaphore acquisition and child execution separately.
  - Pass credential variable names from role dispatch and resolve their values for failure diagnostics.
requirements-completed: [CFG-007]
coverage:
  - id: D1
    description: Observed command failures preserve safe diagnostics and allow the next call to succeed.
    requirement: CFG-007
    verification:
      - kind: integration
        ref: "uv run --offline --frozen pytest -q tests/test_command_provider.py -k 'failure or timeout or cleanup'"
        status: pass
    human_judgment: false
  - id: D2
    description: Independent callers exercise command defaults, configured parallelism, literal argv, and CLI rejection of embed commands.
    requirement: CFG-007
    verification:
      - kind: integration
        ref: "uv run --offline --frozen pytest -q tests/test_command_provider.py tests/test_cli_config.py"
        status: pass
    human_judgment: false
actuals:
  tokens: 4021
  tasks: 2
  commits: 10
commits: 10
plan_head_before: 6dda423ae8c7b600ca887e4bd5eab8801c2d1191
plan_head_after: 10b4c4e34a013830ae703e0985e3bb49775d8149
duration: 6min
completed: 2026-12-11
status: complete
---

# Phase 34 Plan 02 — Command Provider Limits and Diagnostics Summary

Failed command calls expose the exit code and a credential-safe stderr tail. Independent clients share a bounded command slot pool, and config check rejects command embedding declarations with one diagnostic.

## Task commits

| Task | RED | GREEN |
| --- | --- | --- |
| Safe child failure reporting and cleanup | `b7cff0e` | `64cac67` |
| Concurrent callers, command defaults, and role restrictions | `0a6bf57` | `10b4c4e` |

The measured commit range includes six interleaved commits from plan 34-03. The token estimate uses the realized diff of this plan's five files.

## Verification

- The tracer and its feedback rerun passed all seven selected failure and cleanup cases.
- The planned focused run passed all 125 command provider and CLI config tests. Adding `tests/test_config.py` raised the verified total to 147.
- Scoped Ruff and `git diff --check` passed. The phase orchestrator owns the wave-boundary suite and shared planning state.

## TDD gate compliance

| RED target | Machine verdict | Observed failure |
| --- | --- | --- |
| `test_command_failure_reports_safe_stderr_tail` | `RED_EVIDENCE_OK` | The public call preserved exit code 3 but returned an empty stderr tail. |
| `test_command_slot_wait_is_bounded` | `RED_EVIDENCE_OK` | A caller remained queued past its configured timeout while another child held the slot. |

## Deviations from plan

- Rule 2. Role dispatch now passes the full configuration's diagnostic credential names to the provider, which lets it redact values named by other roles. The child failure tracer verified the change in `64cac67`.
- Rule 1. File validation originally reported `models.embed.argv` as an unknown key for a complete command declaration. The loader now uses its existing role rejection for recognized command-only options. The focused CLI tests verified both declaration forms in `10b4c4e`.

## Self-Check: PASSED

All five changed files and this summary exist. All four task commits are ancestors of HEAD. The repository's two local-path checks passed.

## Corrective execution on PR #84

The separate-session SQLite regression reproduced the validator's macOS result before the fix. With the fix, the queued request acquires the lock for both launcher variants on macOS and Linux. A separate orphan regression verifies that a fresh provider instance times out waiting for the slot if ancestry is lost and work may still be running.

Cleanup uses psutil to identify descendants across sessions. If termination fails or the process table cannot rule out surviving work within the cleanup deadline, the affected permit stays occupied for the provider process lifetime. Unrelated activity with ambiguous ancestry can also cause this conservative result. Windows tests simulate taskkill, launcher waits, surviving descendants and creator lookup. Native Windows execution remains unverified.
