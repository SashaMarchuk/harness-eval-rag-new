---
phase: 60-chunking-audit
plan: "01"
completed: 2026-12-26
---

# Phase 60 chunking audit

Ticket 154 covers the chunking portion of BEN-004. The [audit](../../../docs/audit/chunking.md) records the decision and the timing reversal. The four reports are in `bench/results/chunking/`.

- The reference parity test passed. The optional package tests used local doubles. The real packages ran with pinned extras and offline weights.
- The runner needs distribution names for byte counts. The commands carry the version pins.
- The three current-first comparison commands reproduced the published output. A separate bootstrap calculation confirmed the ranking. Fixed and current repeats matched every quality field.
- Pytest found a duplicate module name. The benchmark tests now use `bench/test_chunking_audit.py`.
- `uv run ruff check .` passed. `openspec validate --all --strict` passed all 23 checks.
- `git diff --exit-code 0310fc3 -- src/mnv pyproject.toml uv.lock` passed against the phase plan commit.
- `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run pytest tests bench` passed 2,691 tests with five model tests deselected.
