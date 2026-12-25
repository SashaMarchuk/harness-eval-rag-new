---
phase: 54-ticket-143-answer-mode-and-cited-responses
plan: "01"
subsystem: cli
tags: [python, retrieval, citations]
requires:
  - phase: 40
    provides: Hybrid search across stores
provides: [build_answer, ask, AnswerSettings]
affects: [54-02, 54-03]
actuals:
  tokens: 6226
  tasks: 3
  commits: 6
commits: 6
plan_head_before: 3ef38faef5327abb0793cc25935daddee1dfbd95
plan_head_after: 2ad3f7c74834906dceb91e2331983fad56fea4c5
tech-stack:
  added: []
  patterns: [shared JSON result, delimited command input]
key-files:
  created: [src/mnv/answer.py, tests/test_answer.py, tests/test_cli_answer.py]
  modified: [src/mnv/cli.py, src/mnv/config.py, src/mnv/role_contracts.py, tests/test_config.py]
key-decisions:
  - Use prompt-local keys for colliding window IDs.
  - Resolve distinct references in reply order.
requirements-completed: [ANS-001, ANS-002]
duration: 5min
completed: 2026-12-25
status: complete
---

# Phase 54 Plan 01 — Cited CLI answers

The CLI now uses the same result dictionary for text and JSON. The answer adapter validates recorded replies and resolves references using the selected windows.

## Task commits

1. CLI trace and adapter — `ab4d9af`, `99dda74`
2. Selection, configuration and budget — `8ee3136`, `209f8b1`
3. Reference checks — `f012c66`, `2ad3f7c`

## Verification

- ANS-001 scenario 1 — `test_cited_answer` passed using the hash index and recorded command reply.
- ANS-001 — `test_collection_selection`, `test_invalid_selection`, `test_context_budget`, `test_answer_settings` and `test_bad_answer_settings` passed.
- ANS-002 scenario 1 — `test_invented_citation` passed. `test_answer_delimiters` and `test_malformed_answer` passed.
- `uv run pytest tests/test_cli_answer.py tests/test_config.py -x` — 86 passed.
- `uv run pytest tests/test_answer.py -x` — 7 passed.
- `uv run pytest tests/test*answer*.py -x` — 12 passed.
- Ruff passed for the seven changed Python files.

## TDD Gate Compliance

The classifier accepted all three JUnit reports with `RED_EVIDENCE_OK`. The initial pytest console format was unsupported. The rerun used pytest's XML reporter.

- RED — `test_cited_answer` found no ask command in help.
- RED — `test_collection_selection` detected duplicate IDs in the prompt.
- RED — `test_invented_citation` found the same citation twice in the valid claim.
- GREEN — All three target assertions passed after their respective changes.

## Deviations

None. The phase orchestrator owns shared progress records. Plans 02 and 03 carry the remaining phase checks.

## Self-Check: PASSED
