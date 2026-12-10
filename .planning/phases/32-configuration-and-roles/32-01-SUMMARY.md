---
phase: 32-configuration-and-roles
plan: "01"
subsystem: configuration
tags: [yaml, argparse, configuration, testing]
requires: []
provides:
  - Model role configuration and installed CLI inspection
  - Shared provider field definitions and defaults
affects: [32-02, 32-03, openai-provider, command-provider]
actuals:
  tokens: 5362
  tasks: 2
  commits: 5
commits: 5
plan_head_before: 38aaf9d57f8e5a8a1fffab601310da58762436d4
plan_head_after: ff4d890fc49fd8f2ef7b22df1dc3e71241177b2b
tech-stack:
  added: [PyYAML 6.0.4 as a direct runtime dependency]
  patterns: [private SafeLoader, scalar environment overrides, typed provider descriptions]
key-files:
  created: [src/mnv/config.py, tests/test_cli_config.py, tests/test_config.py]
  modified: [src/mnv/cli.py, pyproject.toml, uv.lock, tests/test_console_script.py]
key-decisions:
  - Keep typed partial declarations available to callers and enforce provider completeness separately.
  - Retain only the existing PyYAML version and distribution hashes in the direct dependency update.
requirements-completed: [CFG-001, CFG-002]
duration: 8 minutes
completed: 2026-12-10
status: complete
---

# Phase 32 Plan 01 · Configuration and Roles Summary

The installed console can inspect YAML-backed model roles using a shared schema with typed overrides and diagnostics that omit input values.

## Task Commits

| Task | RED | GREEN |
| --- | --- | --- |
| Inspect defaults and the selected file | `f84ae0e` | `03a3083` |
| Resolve files and validate role declarations | `52ad171` | `1683ced` |

Commit `ff4d890` updated the strict dependency declaration test.

## Verification

- The tracer’s installed CLI tests had two expected failures before implementation. The CLI rejected the new arguments and returned status 2. GSD accepted the JUnit evidence. The tracer and its feedback rerun both passed.
- The lookup-order test failed before the second implementation because the console ignored `MNV_CONFIG` and printed the default provider. GSD accepted the JUnit evidence.
- `uv run pytest tests/test_config.py tests/test_cli_config.py -q` passed all 24 tests.
- `uv lock --check` and `uv run ruff check .` passed. The lock diff adds two direct dependency metadata entries and retains the existing distribution hashes.
- `uv run pytest` passed 752 tests. The repository’s default selection deselected four model tests.

## Decisions

- The loader validates the merged declaration’s fields and types. Callers invoke `Config.validate_complete()` when they need a complete provider declaration. This lets the next plan preflight `_env` names before reporting missing provider fields.
- Quoted and plain `off` both disable a role. YAML boolean `false` fails role validation.

## Deviations from Plan

- **Rule 1 · Tests** The full run exposed an exact dependency list assertion in `tests/test_console_script.py`. The test now expects the new pinned direct dependency. The complete console module and the failed-test replay passed after `ff4d890`.

## Self-Check: PASSED

