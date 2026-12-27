---
phase: 78-ticket-172-close-milestone-v11-0-and-archive-first-answer-in
verified: 2026-12-27T23:43:24Z
status: passed
score: 3/3 pre-archive checks
---

# Phase 78 pre-archive verification

The [audit](../../v11.0-MILESTONE-AUDIT.md) maps all seven groups and the macOS maintenance phase to their merge records. The integration tree at f8cbfc3 and the planned tree at 9cde811 agree on all 107 original files. The 14 plan and summary pairs match by stem. All nine IDs and 19 scenarios match the approved change.

## Offline checks

I set HF_HUB_OFFLINE and TRANSFORMERS_OFFLINE to 1. The tests used the default offline selection.

- `openspec validate --all --strict` passed all 26 items.
- `uv run --offline pytest -rx` returned 3745 passed, 5 deselected, 1 xfailed in 385.39s (0:06:25). The expected failure is the strict ranking case in `tests/test_cross_language.py`.
- `uv run --offline ruff check .` passed.
- `uv run --offline pytest tests/test_no_local_paths.py` passed both tests.
- `uv run --offline pytest tests/test_cli_errors.py` passed all 821 tests, including both modes.
- I compared complete stderr bytes in both diagnostic modes. All 18 Drive and trace controls passed. Mixed matches changed only the source field.
- I ran the installed `mnv demo` under the offline project environment with network access denied. Both fresh directories stayed empty. Both runs exited 0 with empty stderr. The empty cache printed the keyword-only notice. The cached run omitted it. I checked the five files for the pinned potion-base-8M revision bf8b056651a2c21b8d2565580b8569da283cab23 using the operator's cache guidance.
- Both runs printed Launch review (Maya, 01:15), Design review (Lin, 02:05) and Support sync (Omar, 00:32). The next commands were `mnv index data`, `mnv search "billing"` and `mnv serve`.
- I ran `mnv index data` on a synthetic transcript. `mnv doctor --offline` returned 1 with store and MCP failures. After `mnv ingest data --embedder hash`, Doctor returned 0 with both checks passing.

The maintenance handoff requires the archive comparisons and repeated gates after this baseline.
