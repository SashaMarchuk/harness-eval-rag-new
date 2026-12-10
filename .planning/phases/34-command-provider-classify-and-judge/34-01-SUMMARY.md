---
phase: 34-command-provider-classify-and-judge
plan: "01"
subsystem: providers
tags: [command, subprocess, openai, json, validation]
requires:
  - phase: 33-openai-compatible-provider
    provides: OpenAI-compatible chat, JSON format negotiation and exact local validation
provides:
  - Configured chat role dispatch through command and OpenAI adapters
  - Shared JSON parsing, wrapper selection, validation and per-item correction
affects: [34-02, 34-03]
tech-stack:
  added: []
  patterns: [literal argv templates, private temporary files, shared role semaphore]
key-files:
  created: [src/mnv/role_chat.py, src/mnv/command_provider.py, tests/test_command_provider.py]
  modified: [src/mnv/provider_json.py]
key-decisions:
  - Use the original argv template to choose the reply source and expand each token once.
  - Select the wrapper field from the exact parsed value and reuse the existing correction builder.
requirements-completed: [CFG-007]
coverage:
  - id: D1
    description: Configured summarize call through a real fake child
    requirement: CFG-007
    verification:
      - kind: integration
        ref: tests/test_command_provider.py#test_configured_summarize_writes_prompt_and_reads_output_file
        status: pass
    human_judgment: false
  - id: D2
    description: Exact wrapper selection and per-item correction across role adapters
    requirement: CFG-007
    verification:
      - kind: integration
        ref: tests/test_command_provider.py#test_bounded_correction_and_next_item
        status: pass
    human_judgment: false
actuals:
  tokens: 5374
  tasks: 2
  commits: 9
commits: 9
plan_head_before: 38c60b64b0555b3a1df3c222ad5f8b228f4ed798
plan_head_after: 46dc2a65d8f4ac9f22e22a06d2921832e1ee237c
duration: 6min 20s
completed: 2026-12-11
status: complete
---

# Phase 34 Plan 01: Configured Chat Transport Summary

`chat_role_json` connects the four chat roles to the configured adapter and applies the same exact JSON validation and correction to both.

## Task commits

| Task | RED | GREEN |
| --- | --- | --- |
| Configured summarize call with stdin and file output | `2946176` | `e9190f2` |
| Role dispatch and exact wrapper validation | `ad239e4` | `46dc2a6` |

The measured Git range contains both concurrent wave 1 plans. The diff estimate above covers this plan's four files.

## Verification

- Task 1 RED ran `test_configured_summarize_writes_prompt_and_reads_output_file` with JUnit output, exited 1 and returned `RED_EVIDENCE_OK`. The test assertion found the configured chat API absent.
- `uv run --offline --frozen pytest -q tests/test_command_provider.py -k summarize` passed the tracer and its feedback rerun.
- Task 2 RED ran `test_wrapped_reply_preserves_exact_numbers` with JUnit output, exited 1 and returned `RED_EVIDENCE_OK`. The test assertion failed because the unselected wrapper lacked the required property at the top level.
- `uv run --offline --frozen pytest -q tests/test_command_provider.py tests/test_openai_json.py tests/test_cli_config.py` passed 150 tests. Scoped Ruff and `git diff --check` passed.
- The phase orchestrator owns the wave-boundary suite and shared planning state.

## Deviations from Plan

None.

## Self-Check: PASSED
