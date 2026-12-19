---
phase: 49-ticket-88-command-provider-timeout-containment
plan: "01"
status: complete
subsystem: testing
tags: [command-provider, pytest, subprocess]
requires: []
provides: [Command-provider timeout documentation and offline regression coverage]
affects: [Command provider]
actuals:
  tokens: 1494
  tasks: 2
  commits: 2
commits: 2
plan_head_before: 2668c006a5549735d405f6c18920fe00ddf6a1d2
plan_head_after: 78992ef0a47be56b110f87a58196e65fc2ff5bc0
tech-stack:
  added: []
  patterns: [SQLite exclusive transaction, fixture-owned subprocess]
key-files:
  created: []
  modified: [README.md, tests/test_command_provider.py]
key-decisions: []
patterns-established: [Worker readiness after environment assertions and lock acquisition]
requirements-completed: [CFG-007]
coverage:
  - id: D1
    description: Rebuilt worker environment regression
    requirement: CFG-007
    verification:
      - kind: integration
        ref: "UV_OFFLINE=1 uv run pytest tests/test_command_provider.py -k replaced_env"
        status: pass
    human_judgment: false
  - id: D2
    description: Independent worker survival and shared permit behavior
    requirement: CFG-007
    verification:
      - kind: integration
        ref: "UV_OFFLINE=1 uv run pytest tests/test_command_provider.py -k 'replaced_env or windows_timeout_requires_confirmed_cleanup or unrelated_orphan or preserves_other_active_slot or short_timeout_releases_slot'"
        status: pass
    human_judgment: false
duration: 1min 41s
completed: 2026-12-20
---

# Phase 49 Plan 01: Command-provider timeout containment Summary

The timeout documentation now covers cleanup confirmation and permit retention. A new parameter in the existing local command regression checks environment propagation, slot reuse and independent worker survival. Production files and dependencies were unchanged.

## Task commits

| Task | Commit | Outcome |
| --- | --- | --- |
| 1 | `cf2220c` | Added `replaced_env` to the existing SQLite lock regression and expanded cleanup documentation. |
| 2 | `78992ef` | Added fixture-owned independent process coverage and documented permit retention and timeout diagnostics. |

## Verification evidence

The requirement source is [CFG-007](../../../openspec/specs/providers/spec.md#requirement-cfg-007-command-provider). Tests ran offline on Darwin with Python 3.12.16 and pytest 9.2.0.

| Check | Result |
| --- | --- |
| `UV_OFFLINE=1 uv run pytest tests/test_command_provider.py -k replaced_env` | Passed twice, 1 selected each run. |
| `UV_OFFLINE=1 uv run pytest tests/test_command_provider.py -k 'replaced_env or windows_timeout_requires_confirmed_cleanup or unrelated_orphan or preserves_other_active_slot or short_timeout_releases_slot'` | 13 passed, 48 deselected in 9.48 seconds. |
| `UV_OFFLINE=1 uv run ruff check README.md tests/test_command_provider.py` | Passed. |
| `git diff --check` | Passed. |

The new case executes the native subprocess and SQLite operations. Its independent child belongs to the test runner, has a separate readiness file and is reaped through its own process handle in fixture teardown. The Windows cleanup cases exercise doubles for the platform-specific subprocess and process-inspection operations. Native Windows execution was not available on this host. Existing inherited-environment, unrelated-process, shared-slot and Windows assertions remain intact.

The command-provider module passed all 61 tests. The first full run exposed a README regression in test_command_launcher_readme_documents_timeout_ownership. Commit `9ae4e92` restored the existing example. All nine configuration documentation tests then passed. The final `uv run pytest` passed 2,137 tests with five deselected, and `uv run ruff check .` passed.

## Deviations from Plan

The README correction above preserved the existing documentation test.

## Self-Check: PASSED

Both modified files exist, both task commits are ancestors of HEAD, and neither task commit deleted tracked files.
