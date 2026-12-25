---
phase: 54
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 54 — Validation strategy

Use the hash embedder, temporary stores, recorded role replies and in-process HTTP. Run each task's checks before moving on. Add each new test before its implementation. Record the actual test names and outcomes here during execution.

| Task | Scenario references | Check | Status |
|---|---|---|---|
| 54-01-1 | ANS-001 #1 | test_cited_answer | Pending |
| 54-01-2 | ANS-001 boundaries | CLI and config suite | Pending |
| 54-01-3 | ANS-002 #1 | test_invented_citation | Pending |
| 54-02-1 | ANS-003 #1, ANS-005 #1 | test_rerank_by_classify, test_nothing_relevant | Pending |
| 54-02-2 | ANS-004 #1, ANS-005 #2 | test_two_claims, test_nothing_cited | Pending |
| 54-02-3 | ANS-004 | tests/test_config_docs.py | Pending |
| 54-03-1 | ANS-001 #2, MCP-010 #1–4 | test_access_applies and HTTP policy suite | Pending |
| 54-03-2 | ACC-003 #1–2 | test_matrix_retrieval, test_answers_respect_access | Pending |
| 54-03-3 | Group 1 | All gates below | Pending |

## Phase gates

- `uv run pytest tests/test*answer*.py -x`
- `uv run pytest tests/test_http*.py -x`
- `uv run pytest`
- `uv run ruff check .`
- `openspec validate add-answers-and-evals --strict`

## Verification handoff

Record command results, fixture evidence and group 1 task coverage for 54-VERIFICATION.md. Leave groups 2 and 3 for their own phases.
