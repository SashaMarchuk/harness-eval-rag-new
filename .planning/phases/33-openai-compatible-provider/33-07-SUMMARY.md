---
phase: 33-openai-compatible-provider
plan: "07"
subsystem: documentation
tags: [openai, ollama, configuration, offline-tests]
requires:
  - phase: 33-openai-compatible-provider
    provides: Configured chat, JSON replies, and embedding calls from 33-01 through 33-03
provides:
  - Tested local Ollama and hosted OpenAI configurations in the README
affects: [33-openai-compatible-provider]
tech-stack:
  added: []
  patterns: [README YAML integration tests with a guarded transport]
key-files:
  created: []
  modified: [README.md, tests/test_config_docs.py]
key-decisions:
  - "Use BGE-M3 and Qwen2.5 3B for local Ollama."
  - "Use text-embedding-3-small and GPT-5.4 mini for hosted OpenAI."
requirements-completed: [CFG-004, CFG-005, CFG-006, EMB-001]
commits: 4
plan_head_before: 44e68b0090a34aa2cd73aa4b1add0e0446a47a69
plan_head_after: 8a32ab7f64fd979f2fd4de142a4e45ba6f5c2a0a
actuals:
  tokens: 1981
  tasks: 2
  commits: 4
duration: 3min
completed: 2026-12-10
status: complete
---

# Phase 33 Plan 07 Provider Examples Summary

The README includes working configuration examples for local multilingual embeddings and chat through Ollama, and for hosted embeddings and chat through OpenAI.

## Task Commits

1. Local Ollama example. RED `f27a112`, GREEN `1189a9d`.
2. Hosted OpenAI example. RED `1aaff97`, GREEN `8a32ab7`.

## Verification

- The GSD JUnit checker accepted both RED records. Each target ran and failed at the assertion for its missing fenced YAML block.
- The local tracer passed twice. The documented YAML ran through the real loader, chat API, structured chat API and embedding backend. The fake received the documented URL and model IDs and observed no Authorization header.
- All five configuration documentation tests passed. The hosted example used the documented URL and model IDs, and a synthetic bearer credential reached the guarded fake on every request.
- The documentation and portable-path tests passed together with seven tests. Repository Ruff and `git diff --check` passed.
- The orchestrator owns the full-suite wave gate.

## Deviations from Plan

None.

## Self-Check: PASSED

The README and its test module exist. All four task commits are ancestors of the recorded plan head.
