---
phase: "31"
slug: retrieval-eval-ticket-62-eval-001
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-09"
---

# Phase 31 validation strategy

Use the pytest configuration in pyproject.toml and the existing offline fixture. Start each implementation task with the corresponding failing test, then run the focused suite. Run the default suite and Ruff after integration.

| Task | EVAL-001 evidence | Check during execution |
| --- | --- | --- |
| 31-01-01 | The questions, The metrics, Output | Use tests/test_eval.py to compare the fixture with the spec and check exact stdout, CLI defaults and overrides. Exercise cutoff boundaries, stored parent identity and denominator with controlled results. |
| 31-01-02 | CI thresholds with the hash embedder | Ingest the sample corpus into a fresh hash store and check the two gates in ordinary pytest. Run the focused suite, then uv run pytest and uv run ruff check . |
| 31-01-03 | Thresholds with the real model and ticket comment 3 | Use a fresh model2vec store, the pinned cache and uv run pytest -m model once outside CI. Capture both CLI outputs and their commands in the execution summary for the PR validation section. |

The focused command is `uv run pytest -q tests/test_eval.py`. The first task creates that module. Measurements and test results are pending execution. During shipping, compare the PR validation section against the execution summary for both backends.
