---
phase: 58-ticket-162-benchmark-set-and-baseline
plan: "01"
requirements-completed: [BEN-001, BEN-002]
completed: 2026-12-26
---

# Phase 58 benchmark set and baseline

Commit c9ac68f adds 40 synthetic meetings, 240 retrieval queries and 60 answer cases. The inventory records five readers, four meeting languages and three pairs of related meetings. All queries use English. The offline test runs the hash pipeline through the CLI and checks both regression limits.

The first meeting passed the tracer checks. The full corpus check found three questions with shared words. Removing their paraphrase tags left 126 qualifying questions.

## Measurements

Both runs used fresh stores with HF_HUB_OFFLINE=1 and no inherited model configuration. Each scored 240 queries with zero exclusions. The default run used the cached pinned revision. The hash run used an explicit hash configuration. The saved metrics match the CLI output.

| Embedder | recall@5 | mrr@10 | ndcg@10 |
| --- | ---: | ---: | ---: |
| model2vec | 0.5541666666666667 | 0.4601190476190476 | 0.457839795094063 |
| hash | 0.45416666666666666 | 0.38326719576719576 | 0.36787633148740817 |

## Checks

- `uv run pytest tests/test_benchmark.py` passed 20 tests.
- `uv run ruff check .` passed.
- `openspec validate --all --strict` passed.
- The staged diff passed the whitespace and credential checks.
- `uv run pytest` passed 2673 tests with 5 deselected by the offline configuration.
