---
phase: 34-command-provider-classify-and-judge
plan: "03"
subsystem: providers
tags: [classify, judge, structured-json, command, openai]
requires:
  - phase: 34-command-provider-classify-and-judge
    provides: Configured adapter dispatch and shared local JSON validation from plan 34-01
provides:
  - Public role functions in mnv.role_contracts
affects: [routing, reranking, evaluation]
tech-stack:
  added: []
  patterns: [collision-free data delimiters, exact validation before float conversion]
key-files:
  created: [src/mnv/role_contracts.py, tests/test_role_contracts.py]
  modified: []
key-decisions:
  - Use explicit separators to preserve individual texts in the shared data block.
  - Start the judge rubric at version 1 and describe 0.5 as uncertainty.
requirements-completed: [CFG-008, CFG-009]
coverage:
  - id: D1
    description: Role contracts on the command and OpenAI adapters
    requirement: CFG-008
    verification:
      - kind: integration
        ref: tests/test_role_contracts.py#test_classify_billing_loads_config
        status: pass
      - kind: integration
        ref: tests/test_role_contracts.py#test_classify_corrects_once_then_fails_only_one_item
        status: pass
    human_judgment: false
  - id: D2
    description: Versioned judge prompts and response handling
    requirement: CFG-009
    verification:
      - kind: integration
        ref: tests/test_role_contracts.py#test_judge_uses_versioned_rubric_and_keeps_texts_ordered
        status: pass
      - kind: integration
        ref: tests/test_role_contracts.py#test_judge_corrects_once_then_fails_only_one_item
        status: pass
    human_judgment: false
actuals:
  tokens: 3148
  tasks: 2
  commits: 6
commits: 6
plan_head_before: b7cff0e1e05aea93bb7974502172679ec3157684
plan_head_after: c7bc5f8427beeee64a356837c4914b820bc1406a
duration: 3min 30s
completed: 2026-12-11
status: complete
---

# Phase 34 Plan 03 — Role Contracts Summary

`mnv.role_contracts` sends classify and judge calls through the configured role adapter and checks model scores at their original JSON precision before returning them.

## Task commits

| Task | RED | GREEN | Refactor |
| --- | --- | --- | --- |
| Classify | `375e6dd` | `b0a2f93` | |
| Judge | `edd616f` | `bb4c091` | `c7bc5f8` |

The measured Git range includes one interleaved 34-02 commit. The token estimate covers the two files delivered by this plan.

## Verification

- The classify tracer and its feedback rerun each passed 18 cases.
- `uv run --offline --frozen pytest -q tests/test_role_contracts.py tests/test_openai_json.py` passed 84 tests. Scoped Ruff and `git diff --check` passed.
- Tests exercise actual subprocess stdin and mock HTTP requests without a live model. The phase orchestrator owns the wave-wide checks and shared planning state.

## TDD Gate Compliance

| RED target | Machine verdict | Semantic assessment |
| --- | --- | --- |
| `test_classify_billing_loads_config[command]` | `RED_EVIDENCE_OK` | The billing case failed at the public module availability assertion. |
| `test_judge_uses_versioned_rubric_and_keeps_texts_ordered` (command, supported) | `RED_EVIDENCE_OK` | The supported rubric case failed at the public judge availability assertion. |

## Deviations from Plan

None.

## Self-Check: PASSED

Both deliverables exist and all five task commits are ancestors of HEAD.
