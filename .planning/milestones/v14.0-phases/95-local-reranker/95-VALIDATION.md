---
phase: 95
slug: local-reranker
status: complete
nyquist_compliant: true
wave_0_complete: true
---

# Phase 95 validation

Use offline fakes and the hash embedder. Run the focused commands after each task and the full suite before completion. Read the canonical references in the plan.

| Task | Reference | Evidence |
|---|---|---|
| 1 | ANS-003, Rerank by classify | tests/test_cli_answer.py::test_rerank_by_classify |
| 1 | ANS-003, Local reranking order | tests/test_cli_answer.py::test_rerank_by_local |
| 1 | ANS-003 | tests/test_cli_answer.py::test_rerank_off, test_rerank_ties, test_rerank_lazy_load |
| 1 | ANS-003 | tests/test_config.py, tests/test_answer.py |
| 2 | ANS-003, Local reranking without the extra | tests/test_cli_answer.py::test_rerank_missing_extra, ONB-003 |
| 2 | Ticket 200 packaging | Default tree comparison and lock check |
| 3 | ANS-003, Local reranking order | tests/test_config_docs.py and README review |
| 3 | Ticket 200 review | Human sign-off on pyproject.toml and uv.lock |
| 3 | Ticket 200 manual check | Cached CPU run below |
| 3 | Repository gates | Full offline pytest, Ruff and strict OpenSpec validation |

## Manual check

After package approval, use the cached revision with `HF_HUB_OFFLINE=1` and `uv run --offline --locked --extra rerank`. In a separate Python session invoke the production scorer with a synthetic question about a release date and three passages. Put the direct date answer second. Check CPU execution, finite scores and the top result. Repeat in the same process to verify reuse. Record revision, runtime, device and scores. If the cache lacks the required files, report the blocker without downloading weights.

See [execution evidence](95-01-SUMMARY.md) for the approval and CPU results.

## Sign-off

- [x] Focused tests and all repository gates passed.
- [x] Human review and cached CPU evidence recorded.
- [x] Validation status updated after execution.
