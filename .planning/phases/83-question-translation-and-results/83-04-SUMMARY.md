---
phase: 83-question-translation-and-results
plan: "04"
subsystem: web
tags: [fastapi, search, translation]
requires:
  - phase: 83-01
    provides: Shared search and question metadata
provides: [Local web search, store-backed meeting links, configuration guidance]
affects: [web, api, documentation]
tech-stack:
  added: []
  patterns: [Shared store retrieval, escaped server-rendered HTML]
key-files:
  created: [tests/test_question_web.py, docs/question-search.png]
  modified: [src/mnv/cli.py, src/mnv/api.py, src/mnv/web.py, tests/test_config_docs.py, README.md, openspec/changes/translate-to-english/design.md]
key-decisions:
  - Use utterance hits for direct meeting links.
  - Preserve empty API lists with question metadata in a response header.
requirements-completed: [TRN-004, TRN-008]
actuals:
  tokens: 8110
  tasks: 2
  commits: 11
commits: 11
plan_head_before: f48168e1d4ef22f71871fa9656d8e387fec6230e
plan_head_after: 4916d9685984d5ddbf620da3e1b45ed2185c765a
duration: 6min
completed: 2026-12-28
status: complete
---

# Phase 83 Plan 04 — Local web search and documentation

The local page now uses the shared search path and links results to their source rows. The configuration guide and design reflect the question detector. The synthetic screenshot for PRC-001 is `docs/question-search.png`.

## Task commits

- `ffa350e` connected local search and added recorded web tests.
- `87078b0` fixed mixed-store links, tested empty responses and captured the page.
- `b18dd50` updated the design, configuration guide and documentation tests.

## Verification

The new web test initially returned HTTP 503. The documentation test initially found no question section. Both passed after implementation.

- `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_web.py tests/test_api.py tests/test_web.py tests/test_cli_serve.py` passed 114 tests.
- The same command with `tests/test_web_meeting.py` passed 145 tests.
- `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_config_docs.py` passed 16 tests.
- `uv run --offline ruff check src/mnv/api.py src/mnv/web.py tests/test_question_web.py tests/test_config_docs.py` passed.

The phase orchestrator owns the shared planning lock, the full validation matrix and the final gate results.

## Deviations from plan

The orchestrator assigned this plan alongside the other execution work. The measured commit count includes concurrent work. The three task commits above cover this plan.

## Self-Check: PASSED
