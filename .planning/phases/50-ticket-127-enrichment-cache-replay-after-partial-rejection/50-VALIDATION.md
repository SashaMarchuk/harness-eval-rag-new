---
phase: "50"
slug: ticket-127-enrichment-cache-replay-after-partial-rejection
status: complete
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-25"
---

# Phase 50 validation strategy

Use the recorded command provider and offline pytest configuration in pyproject.toml. Run the new case by its pytest node before and after the fix. Record the first failing assertion and the subsequent passing run.

| Check | Evidence to collect during execution |
| --- | --- |
| Rebuild fixture | Compare the rendered prompt and underlying utterances across the edit. |
| Planning and replay | Inspect the dry-run estimate and provider log, then read the published decision rows under the zero-call budget. Compare their IDs and text to the first publication. |
| Transcript-sensitive rejections | Run the existing cross-segment person test in tests/test_enrich_cache.py. |
| Enrichment regression | Run `uv run pytest tests/test_enrich_*.py`. |
| Repository checks | Run `uv run pytest` and `uv run ruff check .`. |

All checks passed. See the [verification results](50-VERIFICATION.md). See [ENR-005 (cache and limits)](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md#requirement-enr-005-cache-and-limits).
