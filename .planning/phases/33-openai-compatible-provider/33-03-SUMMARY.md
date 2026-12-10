---
phase: 33-openai-compatible-provider
plan: "03"
subsystem: embeddings
tags: [openai, httpx, numpy, offline-tests]
requires:
  - phase: 33-01
    provides: Shared provider transport and scripted HTTP test fixture
provides:
  - Factory-selected remote embedding backend with measured identity
  - Ordered embedding batches and a cumulative truncation count
affects: [33-04, 33-05, 33-06]
tech-stack:
  added: []
  patterns: [batch index restoration, normalization with double-precision accumulation]
key-files:
  created: [src/mnv/openai_embeddings.py, tests/test_openai_embeddings.py]
  modified: [src/mnv/embeddings.py]
key-decisions:
  - Query embedding returns a single one-dimensional vector.
  - The remote embedding instance owns its provider lifetime and counts cuts over that lifetime.
requirements-completed: [CFG-005, EMB-001]
commits: 9
plan_head_before: 185ce2b43c62a11c08c70f36882726a2c32df9b0
plan_head_after: dc569a252dcded2e9e6c3ee2b8ce06b51dd121d9
actuals:
  tokens: 4466
  tasks: 2
  commits: 9
duration: 11min
completed: 2026-12-10
status: complete
---

# Phase 33 Plan 03 Summary

The embedding factory builds an OpenAI-compatible backend that measures its vector width with a raw probe and returns normalized document and query vectors in input order.

## Task Commits

1. Role-backed factory, probe, and query operation. RED `5af2a94`, GREEN `546ca68`.
2. Ordered batches, word-boundary truncation, and blank rows. RED `87c2864`, GREEN `63be54a`.

The measured commit range includes five concurrent Plan 33-02 commits on the shared harness branch.

## Verification

- The GSD JUnit checker accepted both RED results. The tracer test executed the factory and rejected its missing role-configuration interface. The batching test completed an embedding call and observed request sizes of 1 and 70 in place of 1, 32, 32, and 6.
- The tracer rerun passed both fake endpoint profiles. Requests showed one raw probe and separate document and query prefixes. The backend reported the probed width and preserved the model's colon-delimited tag.
- The focused suite passed all 36 tests. It covered the 70-row, 1,024-dimensional fixture, explicit dimensions, indexed response order, blank and empty inputs, malformed and zero vectors, word boundaries, and a single cut count across a request retry.
- The cache-only pinned embedding test passed. Ruff and `git diff --check` passed. The orchestrator owns the shared full-suite regression gate for Wave 2.

## Integration

`get_embedder(name, role=role)` builds the selected backend. Call `embed(texts)` for a matrix or `embed_query(text)` for a single vector. The remote instance exposes `name`, `dimension`, `cut_count`, and `close()`.

## Deviations from Plan

The shared harness runs the full regression suite once for the wave. The executor ran both focused checks and the cache-only model test and left shared planning state to the orchestrator.

## Self-Check: PASSED

All three implementation and test files exist. The four task commits are ancestors of the recorded plan head.

## Corrective execution

The embedder now scales each row by its largest absolute component before computing its norm and converting to float32. Fake-provider tests check signed direction at subnormal and large scales, including integers beyond float64 range.

The second correction decodes long integer tokens in embedding responses directly as Decimal. The regression reproduced a provider error on the plain 4,301-digit components before the fix. After the fix, the in-process provider returned identical float32 unit vectors for the plain and exponent forms of the same signed components.
