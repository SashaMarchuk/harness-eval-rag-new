---
phase: "52"
slug: ticket-137-short-segment-phrase-validation-and-replay
status: planned
nyquist_compliant: true
wave_0_complete: false
created: "2026-12-25"
---

# Phase 52 validation

Use the recorded provider and default hash embedder. Set UV_OFFLINE=1 and HF_HUB_OFFLINE=1 for all commands.

| Task | Reference | Evidence |
| --- | --- | --- |
| 52-01-01 | ENR-002, CFG-006 | Capture the title CLI failure and rerun after the shared fix. |
| 52-01-02 | ENR-002, ENR-001, ENR-005 | Capture the summary, current and legacy seeds, and failed correction baselines. Rerun the focused selection including existing English, product, German and Spanish controls. Inspect provider logs, stored notes and cache snapshots. |
| 52-01-03 | Ticket 137 | Record enrichment and full offline suite counts, Ruff output and the integration diff. |

Focused selection

```sh
uv run pytest -q tests/test_enrich_publication.py tests/test_enrich_cache.py -k 'segment_language or invalid_language_correction or short_english or same_script_language_mismatch'
```

Final checks

```sh
uv run pytest -q tests/test_enrich*.py
uv run pytest -q
uv run ruff check .
git diff --check ho/20261225-095339-313a8f...HEAD
git diff --stat ho/20261225-095339-313a8f...HEAD
git diff ho/20261225-095339-313a8f HEAD
```

Record the integration revision and inspect the full diff for preserved Drive tests, stdio tools and candidate coverage. No manual check is needed.
