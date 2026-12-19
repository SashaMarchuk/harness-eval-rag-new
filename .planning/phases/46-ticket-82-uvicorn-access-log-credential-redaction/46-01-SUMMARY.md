---
phase: 46-ticket-82-uvicorn-access-log-credential-redaction
plan: "01"
subsystem: cli
tags: [uvicorn, logging, credential-redaction, pytest]
requires: []
provides:
  - Credential-aware Uvicorn access formatter
  - Offline CLI integration regression
affects: [serve]
actuals:
  tokens: 1144
  tasks: 2
  commits: 2
commits: 2
plan_head_before: 366ee10e19bda97ba895b54f02f926cea155f679
plan_head_after: 4acf3d4e00e0ae645867d403f9348d68266f4762
tech-stack:
  added: []
  patterns: [Uvicorn access formatter, isolated loopback CLI test]
key-files:
  created: []
  modified: [src/mnv/cli.py, tests/test_cli_serve.py]
key-decisions: []
requirements-completed: [CFG-003]
coverage:
  - id: D1
    description: Credential-aware logging with a normal access-log control
    requirement: CFG-003
    verification:
      - kind: integration
        ref: tests/test_cli_serve.py::test_serve_redacts_configured_value_in_access_output
        status: pass
    human_judgment: false
duration: 4min 11s
completed: 2026-12-20
status: complete
---

# Phase 46 Plan 01: Uvicorn access logging Summary

**The CLI configures Uvicorn's access formatter with the existing diagnostic redaction helper and an isolated CLI regression covers its output.**

## Performance

- Duration: 4min 11s
- Started: 2026-12-19T20:32:21Z
- Completed: 2026-12-19T20:36:32Z
- Tasks: 2
- Files modified: 2

## Accomplishments

- Added `_ServerAccessFormatter`, which delegates native formatting to Uvicorn and uses `redact_diagnostic` on the formatted message.
- Configured this formatter in the same invocation-scoped copy of the logging configuration already used for server diagnostics.
- Added an installed-CLI regression with a temporary configuration, loopback ephemeral port, a finite startup deadline, bounded child cleanup and captured terminal output. Requests use a standard-library HTTP opener with proxies disabled.
- Extended the regression with a normal HTML response and access-line check from the same server.

## Task Commits

1. `b489674` — fix(46-01): redact formatted server access diagnostics
2. `4acf3d4` — test(46-01): preserve ordinary server access logging

## Verification

| Command | Result |
|---|---|
| `uv run pytest tests/test_cli_serve.py::test_serve_redacts_configured_value_in_access_output` | 1 passed; repeated tracer check passed |
| `uv run pytest tests/test_cli_serve.py` | 9 passed in 1.35s |
| `uv run pytest` | 2126 passed, 5 deselected by the default test selection in 181.37s |
| `uv run ruff check .` | All checks passed |

## Deviations from Plan

None. Both tasks were executed as planned. The standalone ticket is recorded independently of the current v8.0 milestone position.

## Self-Check: PASSED

Both modified files exist and both task commits are ancestors of HEAD.
