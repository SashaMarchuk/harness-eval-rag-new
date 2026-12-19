---
phase: "42"
slug: enrichment
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-20"
---

# Phase 42 validation strategy

Use pytest from pyproject.toml with the existing hash embedder and a temporary collection. The first fixture task supplies synthetic meetings and recorded JSON under `tests/fixtures/enrich/`. Subsequent tasks reuse those files through the CLI and inspect DuckDB rows, cache contents, invocation counts, diagnostics and exit codes. Provider transport tests use local fakes.

Run each task’s automated check before committing it. At phase completion run the full offline suite with `uv run pytest` and lint with `uv run ruff check .`. Runtime has not been measured. Application checks remain pending until execution.

## Coverage

The task verification blocks identify the automated checks for ENR-001 through ENR-005, task group 1 fixtures and phase context decisions 1–3. The enrichment delta spec supplies the expected observations for each named scenario.
