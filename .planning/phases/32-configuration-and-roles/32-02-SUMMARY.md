---
phase: 32-configuration-and-roles
plan: "02"
subsystem: configuration
tags: [credentials, ingest, cli, testing]
requires:
  - phase: 32-01
    provides: Typed model role declarations and configuration inspection
provides:
  - Environment credential presence checks in the installed CLI
  - Configured local embedder selection and an early disabled-role error
affects: [32-03, openai-provider]
actuals:
  tokens: 3543
  tasks: 2
  commits: 7
commits: 7
plan_head_before: 63759d144c0c02e40e032c4b7a9a74aa7de4bd45
plan_head_after: cefdd68fea015a05594447799474d0c42eff6680
tech-stack:
  added: []
  patterns: [credential presence checks, local embedder precedence before store access]
key-files:
  created: []
  modified: [src/mnv/config.py, src/mnv/cli.py, tests/test_cli_config.py, tests/test_cli_ingest.py]
key-decisions:
  - Load and validate ingest configuration before selecting the effective embedder.
  - Treat a variable named as a credential as credential data when its name overlaps the configuration override namespace or the legacy embedder selector.
requirements-completed: [CFG-002, CFG-003]
duration: 5 minutes
completed: 2026-12-10
status: complete
---

# Phase 32 Plan 02 · Credential Inspection and Local Ingest Summary

The console reports required credential names and validates their presence. Ingest selects the configured local embedder and rejects a disabled role before touching the store.

## Task Commits

| Task | RED | GREEN |
| --- | --- | --- |
| Inspect a role with an environment-backed credential | `10e41e8` | `64b5c85` |
| Apply the effective local role before opening the ingest store | `2c73d8b` | `cefdd68` |

The measured branch range includes three interleaved Plan 32-03 commits. The table lists the four Plan 32-02 task commits.

## Verification

- The credential tracer initially failed five expected assertions. The partial declaration returned a missing-provider diagnostic before checking the named variable. The JUnit evidence passed the GSD RED gate.
- `uv run pytest tests/test_cli_config.py tests/test_config.py -q` passed all 35 tests. The tracer rerun `uv run pytest tests/test_cli_config.py -q` passed all 15 tests.
- The ingest RED run failed four expected assertions. A disabled role reached the existing store and returned a backend conflict. The JUnit evidence passed the GSD RED gate.
- `uv run pytest tests/test_cli_ingest.py tests/test_cli_semantic.py -q` passed all 55 tests. Coverage includes installed CLI selection precedence, fresh and existing store preservation, and semantic retrieval with a different current role.
- `uv run ruff check .` and `git diff --check` passed. The phase orchestrator owns the final full-suite run.

## Deviations from Plan

- **Rule 1 · Credential alias collision** The ingest RED run exposed a diagnostic that echoed a credential when the declaration named `MNV_EMBEDDER` as its variable. Commit `cefdd68` reserves that variable for credentials in this case and selects the configured local embedder. The regression test passed.

## Self-Check: PASSED
