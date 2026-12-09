---
phase: "25"
slug: search-by-meaning
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-09"
---

# Phase 25 validation

The scenario names below refer to the [SEM-001 delta spec](../../../openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md). The evidence column identifies what to inspect during execution.

| SEM-001 scenario | Task | Evidence |
|---|---|---|
| Result lines | 25-01-02 | Parsed rank, layer, ID, score precision, time, attribution and snippet for each projection. Include a mid-word cutoff and a meeting summary. |
| A question finds the batch job line | 25-01-01 | Installed CLI exit status, exact utterance ID and stdout line count using the sample store. |
| Meetings only | 25-01-02 | Count, all three meeting IDs and first result for the spec's query. |
| The store's embedder is used | 25-01-01, 25-01-02 | Hash ingest followed by a conflicting environment. Guard model construction and check the default-layer billing invocation. |
| No store | 25-01-03 | Exit status, empty stdout, one ingest diagnostic on stderr and unchanged temporary directory. |
| Bad arguments | 25-01-03 | Parameterized parse failures for all five examples before store access. Check status, stderr usage and empty stdout. |

## Test execution

| Task | Command from repository root | Additional evidence |
|---|---|---|
| 25-01-01 | `uv run pytest -q tests/test_cli_semantic.py` | As the first step, create this module and the temporary hash-store fixture. Exercise ingest and semantic through the installed console script. |
| 25-01-02 | `uv run pytest -q tests/test_cli_semantic.py` | Check global ties, score ordering before rounding, negative scores, a custom store and limits of 1, 5 and 20. Use the offline fixture in tests/conftest.py. |
| 25-01-03 | `uv run pytest -q tests/test_cli_semantic.py` | Check diagnostics and terminal control handling. |
| 25-01-03, wave gate | `uv run pytest` | Record the complete default suite result. |
| 25-01-03, wave gate | `uv run ruff check .` | Record lint status. |

## Source coverage

| Source | Coverage in plan 25-01 |
|---|---|
| Roadmap goal, ticket #48 and SEM-001 | Tasks 01–03 cover all six scenario rows and both ticket-wide commands. |
| Phase research | Task 01 owns read-only access and persisted identity lookup. Task 02 owns projections and ranking. Task 03 checks input validation and display boundaries. |
| Phase context | This phase has no CONTEXT.md or separately locked decisions. |

The [verification report](25-VERIFICATION.md) records the passing results for all six scenarios and both repository checks.
