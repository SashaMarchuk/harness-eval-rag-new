---
phase: 33-openai-compatible-provider
plan: "04"
subsystem: ingest
tags: [cli, duckdb, embeddings, offline-tests]
requires:
  - phase: 33-03
    provides: Configured remote embedding backend with dimension probing
provides:
  - CLI ingest using the configured OpenAI embedding role
  - Remote store metadata validation and lazy probing for updates
affects: [33-05, 33-06]
tech-stack:
  added: []
  patterns: [metadata-first compatibility checks, transactional store updates]
key-files:
  created: []
  modified: [src/mnv/cli.py, src/mnv/layers.py, src/mnv/store.py, tests/test_cli_ingest.py, tests/test_store.py]
key-decisions:
  - A remote ingest reports a truncation count of zero when every source is unchanged.
  - Store compatibility uses the model tag and measured dimension from the rightmost identity separator.
requirements-completed: [CFG-005, EMB-001]
commits: 9
plan_head_before: 4539a186789caf63d30ff5e66fe862dc1565f63e
plan_head_after: ef79b0716226eb097db9c16a2b78d300c3cca34f
actuals:
  tokens: 5259
  tasks: 2
  commits: 9
duration: 10min
completed: 2026-12-10
status: complete
---

# Phase 33 Plan 04 Summary

CLI ingest now writes all three layers at the configured provider's measured dimension. Stores validate the configured identity before embedding changes and preserve prior data when a provider call fails.

## Task Commits

1. Configured remote ingest. RED `44e68b0`, GREEN `e366f58`.
2. Store compatibility, digest skips, and rollback. RED `653b0fb`, GREEN `ef79b07`.

The measured commit range includes five concurrent Plan 33-07 commits on the shared harness branch.

## Verification

- Both RED cases passed the GSD JUnit evidence checker. The first exercised the CLI with a YAML-configured OpenAI role and failed when the role did not reach the store. The second reopened an unchanged store and observed an unnecessary dimension probe.
- Both tracer runs passed all 63 ingest and store tests. Six new CLI cases checked YAML selection, the environment and explicit overrides, credential-name handling, all three stored vector widths, the request order, and the CLI truncation count.
- The completed plan passed all 70 ingest and store tests. The tests verified zero requests on a matching digest skip or incompatible configured model or width. A measured width change made a probe only. A later provider failure preserved existing metadata, digests, and rows and left a new destination unpublished.
- Ruff and `git diff --check` passed. The orchestrator owns the full regression gate for Wave 3.

## Integration

`ingest(path, store_dir, embedder_name, role=role)` accepts the resolved embed role as an optional keyword. `parse_openai_identity(name)` and `openai_store_dimension(name, dimension, role)` expose store identity parsing and metadata checks for retrieval.

## Deviations from Plan

The orchestrator handles the shared full-suite run and shared planning updates. The executor ran the two plan test commands and the tracer rerun.

## Self-Check: PASSED

All five implementation and test files exist. The four task commits are ancestors of the recorded plan head.
