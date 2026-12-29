---
phase: 94-embedder-decision
fixed_at: 2026-12-29T08:38:25Z
review_path: .planning/phases/94-embedder-decision/94-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 94 Code Review Fix Report

All three findings have fixes and regression tests. The reviewer can check the logic against RNK-003 and EMB-001.

## Fixed issues

### CR-01: Existing stores can trigger a large download

**Status:** Fixed and re-reviewed.

**Commit:** `381fdfe` in `src/mnv/store.py`, `src/mnv/build.py` and `tests/test_store_embedders.py`.

The loader now receives store creation state separately from vector dimensions. A build with a new collection and inserts shares the model across collections. Tests cover missing weights during both update commands and a mixed build with a single download.

### CR-02: An internal alias enables the large download in English mode

**Status:** Fixed and re-reviewed.

**Commit:** `371a8ba` in `src/mnv/embeddings.py`, `src/mnv/cli.py`, `src/mnv/build.py` and `tests/test_store_embedders.py`.

The environment selector validates public choices before resolving the internal alias. Both write commands reject the alias in English mode before loading weights.

### WR-01: Remote mismatch omits the rebuild command

**Status:** Fixed and re-reviewed.

**Commit:** `2487a79` in `src/mnv/store.py` and `tests/test_store_embedders.py`.

The write path supplies the rebuild command to the remote identity check. Tests cover local and remote stores, both write commands, unchanged bytes and zero provider requests. Follow-up commit `ecd89e1` corrected the diagnostic structure after the CLI error inventory rejected the first version during test collection.

## Verification

Checks ran in the assigned ticket worktree. Each change passed Python syntax checks and Ruff on the edited files. `nice -n 10 uv run --offline pytest -q tests/test_store_embedders.py` passed 20, 22 and 26 tests after the respective fixes.

_Fixer: gsd-code-fixer_
