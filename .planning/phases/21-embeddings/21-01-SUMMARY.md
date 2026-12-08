# Phase 21, plan 01

Implemented the signed hash backend and ordinary-test fixture on the assigned harness branch. The golden vector failed at collection before implementation, then passed on Python 3.11.18.

- Offline dependency resolution initially lacked DuckDB registry metadata. Resolved the project lock with registry access during setup. All subsequent checks used UV_OFFLINE=1.
- `uv lock --check && uv sync --locked` passed with 41 packages resolved.
- `uv run pytest -q tests/test_embeddings.py::test_hash_vector` passed (1 test).
- `MNV_EMBEDDER=model2vec HF_HUB_OFFLINE=0 uv run pytest -q tests/test_embeddings.py tests/test_ci_workflow.py` passed (11 tests).
