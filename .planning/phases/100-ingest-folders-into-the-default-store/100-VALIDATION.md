---
phase: 100
slug: ingest-folders-into-the-default-store
status: complete
nyquist_compliant: true
wave_0_complete: true
created: 2026-12-30
---

# Phase 100 validation

Use the existing offline pytest harness. Set HF_HUB_OFFLINE=1 and a temporary MNV_HOME before execution. Record elapsed time and results after each task.

| Task | Plan | Wave | Reference | Check | Status |
|---|---|---|---|---|---|
| 100-01-01 | 01 | 1 | STO-003 (1), STO-001 (3–4) | `nice -n 10 uv run --offline pytest tests/test_store_selection.py tests/test_cli_ingest.py tests/test_config.py` | 236 passed in 77.04 s |
| 100-01-02 | 01 | 1 | STO-001 (6, 8) | `nice -n 10 uv run --offline pytest tests/test_cli_ingest.py tests/test_store.py tests/test_translation_ingest.py` | 213 passed in 92.54 s (including MCP catalogue checks) |
| 100-01-03 | 01 | 1 | STO-003 (2), STO-001 (1, 2, 5, 7) | `nice -n 10 uv run --offline pytest tests/test_store_selection.py tests/test_cli_find.py tests/test_cli_search.py tests/test_build.py tests/test_cli_ingest.py tests/test_store.py` | 269 passed in 86.14 s |

## Final checks

- `nice -n 10 uv run --offline pytest` — 4323 passed, 6 deselected in 574.40 s, exit 0
- `nice -n 10 uv run --offline ruff check .` — passed, exit 0
- `nice -n 10 openspec validate --all --strict` — 26 passed, exit 0
- `nice -n 10 uv run --offline pytest tests/test_no_local_paths.py` — 2 passed, exit 0

The README quick start imported 13 and 9 utterances with the hash embedder. The search from the second directory returned the weekly sync.

After the follow-up commits the four CI shards passed 4510 tests, with 8 model tests deselected. Ruff and the strict OpenSpec validation passed.

After the independent review the four CI shards passed 4525 tests at c8234564, with 8 model tests deselected.
