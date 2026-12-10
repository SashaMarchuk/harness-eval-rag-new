---
phase: 33-openai-compatible-provider
plan: "01"
subsystem: providers
tags: [httpx, openai, configuration, offline-tests]
requires:
  - phase: 32-configuration-and-roles
    provides: Validated model role declarations
provides:
  - Role-scoped HTTP client and shared JSON POST for chat and embedding calls
  - Scripted HTTPX transport and Python IP and DNS guard for provider tests
affects: [33-02, 33-03, 33-06]
tech-stack:
  added: [httpx, jsonschema]
  patterns: [injectable HTTP transport, role-scoped concurrency limiter]
key-files:
  created: [src/mnv/providers.py, tests/test_openai_provider.py]
  modified: [pyproject.toml, uv.lock, tests/conftest.py, tests/test_console_script.py]
key-decisions:
  - Context-managed provider instances own pooled connections and resolve named credentials at call time.
  - Provider errors expose the numeric HTTP status for format negotiation.
requirements-completed: [CFG-004]
commits: 4
plan_head_before: a455a3567dbc23ed9254d8d5c952c8968708965a
plan_head_after: af1b1685fae2381e53cbd6ef80f4f6a2c241c71f
actuals:
  tokens: 7907
  tasks: 2
  commits: 4
duration: 12min
completed: 2026-12-10
status: complete
---

# Phase 33 Plan 01 Summary

A YAML-configured OpenAI-compatible chat role now uses a shared HTTPX client with bounded requests, retries, and sanitized diagnostics.

## Task Commits

1. Chat transport and offline fixture. RED `1311cc5`, GREEN `0936374`.
2. Retry, timeout, concurrency, and error handling. RED `26a4a6c`, GREEN `af1b168`.

## Verification

- GSD's JUnit checker accepted both RED tests. The selected local chat test asserted the absence of the provider API. The selected retry test received HTTP 429 in place of the assistant reply.
- The tracer gate passed all 7 chat tests, including guarded DNS and IPv4 and IPv6 probes in pytest and its child process. The probes also verified Unix socketpairs and subprocess pipes.
- The provider module passed all 20 tests. Request observations confirmed a delay of at least one second between the two 429 attempts, a 7-second HTTPX timeout in all four settings on both attempts, and a peak of two concurrent requests across chat and embeddings. The upstream credential echo was absent from captured errors, logs, streams, artifacts, and request observations.
- `uv lock --check` passed. The locked HTTPX and jsonschema wheel digests match both the research audit and the published release metadata. [HTTPX 0.29.0](https://pypi.org/pypi/httpx/0.29.0/json) and [jsonschema 4.26.0](https://pypi.org/pypi/jsonschema/4.26.0/json).
- `uv run --offline --frozen pytest` completed with 886 passed and 4 model-marked tests deselected by the project configuration. `uv run --offline --frozen ruff check .` and `git diff --check` passed.

## Deviations from Plan

- [Rule 3] Updated the expected runtime dependency list in `tests/test_console_script.py`. The existing exact comparison needed both audited requirements to reflect the changed project metadata. Committed in `0936374` and verified in the full run.

## Self-Check: PASSED

All six implementation and test files exist, and all four task commits are ancestors of the plan head.

## Corrective execution

Concurrent searches create separate HTTP clients. Clients for the same role, endpoint, model and concurrency limit now share a semaphore. The store regression synchronizes two dimension probes and measures peak requests in the offline transport.
