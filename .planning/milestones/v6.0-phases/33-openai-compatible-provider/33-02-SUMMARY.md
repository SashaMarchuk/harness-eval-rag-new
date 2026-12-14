---
phase: 33-openai-compatible-provider
plan: "02"
subsystem: providers
tags: [openai, jsonschema, offline-tests]
requires:
  - phase: 33-openai-compatible-provider
    provides: Role HTTP transport and guarded fake from 33-01
provides:
  - Structured chat entry point in mnv.provider_json
affects: [34-command-provider-classify-and-judge]
tech-stack:
  added: []
  patterns: [process-local response format cache, offline schema validation]
key-files:
  created: [src/mnv/provider_json.py, tests/test_openai_json.py]
  modified: [src/mnv/providers.py]
key-decisions:
  - "Honor local schema references through an offline registry."
  - "Use a boolean role check and fixed validation reasons in correction prompts."
requirements-completed: [CFG-006]
commits: 8
plan_head_before: 5af2a94f0f5290698866a67c27d8032eb8ad374b
plan_head_after: dc569a252dcded2e9e6c3ee2b8ce06b51dd121d9
actuals:
  tokens: 4742
  tasks: 2
  commits: 8
duration: 7min
completed: 2026-12-10
status: complete
---

# Phase 33 Plan 02 Structured Chat Summary

`mnv.provider_json.chat_json` negotiates structured chat through the shared transport, validates parsed results locally, and corrects invalid replies once per item.

## Task Commits

1. Format negotiation. RED `f338cf3`, GREEN `60a577c`.
2. Schema and role validation. RED `a3443b6`, GREEN `ed8c965`, REFACTOR `dc569a2`.

The measured range contains eight commits because plans 33-02 and 33-03 shared the ticket branch. Five commits belong to 33-02.

## Verification

- The GSD JUnit checker accepted both RED records. The hosted format test ran and failed at the structured API availability assertion. The nested schema test ran and failed because the provider returned the original rating of 3.
- The format tracer passed all 13 tests twice. The final scoped run passed all 26 JSON tests. The guarded fake exercised configured local and hosted requests, format reuse across client instances, and isolation by endpoint, model and role.
- The correction checks covered malformed JSON, non-finite numbers, nested constraints, a failed role check, envelope errors, local and unresolved schema references, and success after a previous item exhausted its correction. The scripted invalid value was absent from the correction request, logs and surfaced exception.
- `uv run --offline --frozen ruff check .` and `git diff --check` passed.
- The plan's duplicate full-suite run was stopped at the orchestrator's direction while the newer wave run was underway. The orchestrator owns the full-wave result.

## Implementation Notes

Pass a configured `OpenAIProvider`, messages and schema to `chat_json`. The optional `check(value)` callback returns a boolean. The validator uses a registry with no retrieval callback. [jsonschema validation API](https://python-jsonschema.readthedocs.io/en/stable/validate/) [Referencing registry API](https://referencing.readthedocs.io/en/stable/intro/)

## Deviations from Plan

- [Rule 3] Exposed the HTTP client's canonical base URL, configured JSON mode and safe error factory in `src/mnv/providers.py`. The shared client now carries the necessary negotiation identity and builds redacted diagnostics for the JSON caller. Implemented in `60a577c` and verified with the transport and JSON suites.

## Self-Check: PASSED

Both new files and the updated transport exist. All five listed task commits are ancestors of the recorded plan head.

## Corrective execution

Local schema validation now reads reply numbers and schema bounds in decimal form before returning ordinary JSON values. Offline tests check the number of calls for a value just above a maximum and for exact decimal multiples.

## CFG-006 validator correction

The provider now decodes the assistant content once. Schema validation, the optional role check and the caller share that value. Fractional values retain decimal precision, and integral exponent tokens become integers within the digit limit. The guarded fake reproduced both validator findings before the fix. All 36 structured-reply tests passed afterward, including the correction at the probability boundary and first-request success for both encodings of 10 to the power of 309.
