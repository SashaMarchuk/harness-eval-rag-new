---
phase: 43
slug: mcp-tools-on-stdio
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-25
---

# Phase 43 validation strategy

Use the pytest configuration in `pyproject.toml`, the hash embedder and recorded enrichment replies. Run each task's command after implementation. Run the complete offline suite and Ruff before verification.

| Task | Verification command | Result |
|---|---|---|
| 43-01 task 1 | `uv run pytest tests/test_mcp_server.py -k 'initializes or default_store or missing_store or live_ingest'` | Pending |
| 43-01 task 2 | `uv run pytest tests/test_mcp_query.py tests/test_mcp_server.py -k 'schema or catalogue or example or remote or read_only'` | Pending |
| 43-01 task 3 | `uv run pytest tests/test_config.py tests/test_mcp_server.py -k 'limit or describe'` | Pending |
| 43-02 task 1 | `uv run pytest tests/test_mcp_search_payload.py` | Pending |
| 43-02 task 2 | `uv run pytest tests/test_find.py tests/test_mcp_search_payload.py` | Pending |
| 43-03 task 1 | `uv run pytest tests/test_mcp_fetch_payload.py` | Pending |
| 43-03 task 2 | `uv run pytest tests/test_mcp_fetch_payload.py` | Pending |
| 43-04 task 1 | `uv run pytest tests/test_mcp_server.py tests/test_mcp_retrieval.py tests/test_mcp_query.py` | Pending |
| 43-04 task 2 | `uv run pytest && uv run ruff check .` | Pending |

Existing test modules provide the harness. Add the scenario assertions in their assigned tasks. All checks can run locally without live providers.
