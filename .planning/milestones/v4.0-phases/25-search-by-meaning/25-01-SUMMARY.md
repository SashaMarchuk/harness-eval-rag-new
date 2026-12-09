---
phase: 25-search-by-meaning
plan: "01"
subsystem: cli-and-storage
requires: [24-mnv-ingest]
provides: [layered semantic CLI search]
requirements-completed: [SEM-001]
key-files:
  created: [src/mnv/semantic.py, tests/test_cli_semantic.py]
  modified: [src/mnv/cli.py]
---

# Plan 25-01 execution

The installed semantic command opens the ingest store read-only, selects the recorded backend, and scores the chosen layers with one query embedding. The CLI prints tab-separated fields and formats scores after ranking.

| Task | Regression evidence | Implementation |
| --- | --- | --- |
| 25-01-01 | Two tracer checks failed before the command existed. Both passed after adding utterance search. | 558ec1b |
| 25-01-02 | Five layered retrieval checks failed before adding the segment and meeting projections. All nine tests then passed. | 3fa225e |
| 25-01-03 | Three diagnostic checks failed before implementing blank-query, missing-store and invalid-schema handling. All 18 tests then passed. | a367c89 |

The final tracer runs both ingest and semantic through the installed console script (a10b6a1). Tests exercise all six SEM-001 scenarios, including the conflicting embedder environment. Pinned-model selection uses a test double under the offline test policy.

Repository gates passed. `uv run pytest` reported 545 passed and 2 opt-in model tests deselected. `uv run ruff check .` reported all checks passed.
