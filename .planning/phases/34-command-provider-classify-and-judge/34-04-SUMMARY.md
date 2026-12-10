---
phase: 34-command-provider-classify-and-judge
plan: "04"
subsystem: documentation
tags: [configuration, command-provider, codex, claude, privacy]
requires:
  - phase: 32-configuration-and-roles
    provides: YAML configuration loader and the README configuration reference
  - phase: 33-openai-compatible-provider
    provides: README example tests and a local server example
provides:
  - Loader-tested Codex and Claude CLI examples
  - Per-role guidance for keeping meeting text on local infrastructure
affects: [provider-setup]
actuals:
  tokens: 1120
  tasks: 2
  commits: 5
commits: 5
plan_head_before: 29461765e17a62ccae7709716088bb59c1f85ec2
plan_head_after: 21b0c3b58ebc996c3729e2127e876c15a24acac2
tech-stack:
  added: []
  patterns: [Load fenced README examples with the application configuration loader]
key-files:
  created: []
  modified: [README.md, tests/test_config_docs.py]
key-decisions:
  - Both command examples use the classify role so readers can compare the two configurations directly.
requirements-completed: [CFG-007]
coverage:
  - id: D1
    description: Codex and Claude command examples load with their documented arguments and installation guidance.
    requirement: CFG-007
    verification:
      - kind: integration
        ref: "uv run --offline --frozen pytest -q tests/test_config_docs.py"
        status: pass
    human_judgment: false
  - id: D2
    description: README explains which roles handle meeting text and how to use local servers.
    verification:
      - kind: unit
        ref: "tests/test_config_docs.py#test_readme_meeting_text_privacy_covers_every_role"
        status: pass
    human_judgment: false
duration: 3min
completed: 2026-12-11
status: complete
---

# Phase 34 Plan 04 — Command Provider Examples Summary

The README now includes loader-tested Codex and Claude YAML examples, CLI installation notes, and guidance for keeping meeting text on local infrastructure.

## Task Commits

| Task | RED | GREEN |
| --- | --- | --- |
| Codex example | `d81a7b5` | `f854e62` |
| Claude example and meeting text guidance | `5544fa9` | `21b0c3b` |

The measured commit interval includes one interleaved 34-01 commit from the shared execution branch.

## Verification

- The Codex tracer passed twice with `uv run --offline --frozen pytest -q tests/test_config_docs.py -k codex`.
- `uv run --offline --frozen pytest -q tests/test_config_docs.py` passed all 8 tests, including the existing configuration table and server example checks.
- Documentation and local-path checks passed all 10 tests together. Ruff passed for the changed test module.
- The test suite reads the documented YAML and checks guidance without invoking either CLI. The phase orchestrator owns the wave-wide test and lint gates.

## TDD Gate Compliance

| RED target | Machine verdict | Semantic assessment |
| --- | --- | --- |
| `test_codex_command_readme_example` | `RED_EVIDENCE_OK` | The assertion found the Codex YAML block missing. |
| `test_claude_command_readme_example` | `RED_EVIDENCE_OK` | The assertion found the Claude YAML block missing. |
| `test_readme_meeting_text_privacy_covers_every_role` | `RED_EVIDENCE_OK` | The assertion found the meeting text guidance missing. |

## Deviations from Plan

None.

## Self-Check: PASSED

Both deliverable files exist and all four task commits are ancestors of HEAD.
