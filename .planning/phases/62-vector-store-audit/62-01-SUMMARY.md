---
phase: 62-vector-store-audit
plan: "01"
completed: 2026-12-26
---

# Vector store audit

Completed the store portion of BEN-004 (area audits). The [audit](../../../docs/audit/store.md) includes the pinned commands, four reports, comparison outputs and repeat measurements. Faiss replaced sqlite-vec in the plan because the installed extension lacked inner product.

All three candidates matched all 240 questions, exclusions, aggregates, tags and ordered spans. Independently recomputed the seeded intervals and relative costs and checked the saved output twice. The [review](62-REVIEW.md) added a metadata check and repeated all four benchmarks. The updated audit recommends keeping DuckDB. The USearch repeat matched quality and missed the cost threshold.

- `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run pytest bench/test_store.py bench/test_run.py -x` passed 13 tests.
- `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash UV_OFFLINE=1 uv run pytest` passed 2,673 tests with five model tests deselected in 486.85 seconds.
- `uv run ruff check .` passed.
- `openspec validate --all --strict` passed all 23 checks.
- The diff check passed. Production code and dependency files matched the start of execution.

The shared area requirement remains open for the other audits.
