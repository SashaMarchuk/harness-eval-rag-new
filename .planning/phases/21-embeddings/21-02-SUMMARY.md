# Phase 21, plan 02

Implemented runtime selection, the pinned snapshot loader and its model adapter. Added loader, error, cold-cache and real-model ranking coverage. Updated the README and the ticket-owned context line in openspec/config.yaml. Extended the existing exact dependency assertion to cover the new runtime list.

## Execution checks

- Python 3.11.18, `UV_OFFLINE=1 uv run pytest -q tests/test_embeddings.py` — 10 passed.
- `HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -m model` — 1 passed, 451 deselected in 1.36s with the cached pinned snapshot.
- Phase 21 validation script with network denied and an empty Hugging Face cache — `uv sync --locked` succeeded, `uv run ruff check .` reported “All checks passed!”, and `uv run pytest` reported 451 passed, 1 deselected in 3.65s. The cache contained no files after the run.
- Default and explicit model collections passed the validation script's disjoint-node-ID checks. The three-document comparison passed.
- The existing dependency-list test initially failed on the new packages. Retained exact equality and included all five approved dependencies in the expected list.

Ticket #47 owns the ingest subprocess checks listed in 21-VALIDATION.md, including backend precedence, invalid options and rendering ModelLoadError before creating a store.
