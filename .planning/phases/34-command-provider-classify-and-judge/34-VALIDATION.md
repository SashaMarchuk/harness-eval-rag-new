---
phase: "34"
slug: command-provider-classify-and-judge
status: executed
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-11"
---

# Phase 34 validation

Canonical scenario names refer to [the providers delta](../../../openspec/changes/add-providers-and-readers/specs/providers/spec.md). Record red and green results for each task in its plan summary.

| Wave | Task | OpenSpec scenario or integration | Evidence |
|---|---|---|---|
| 1 | 34-01.1 | CFG-007 A fake command | YAML → summarize → real Python child stdin and output file → validated object |
| 1 | 34-01.2 | CFG-007 A wrapped reply and inherited CFG-006 Fallback / An invalid reply is retried once | Nested selection, exact parser, four chat roles, mode cache, validation detail, request counts and following item |
| 1 | 34-04.1 | CFG-007 Documented CLI agents (Codex) | Parse fenced YAML and check executable, flags and installation guidance |
| 1 | 34-04.2 | CFG-007 Documented CLI agents (Claude), task group 3 privacy note | Parse Claude options and verify installed tools and every-role local-server guidance |
| 2 | 34-02.1 | CFG-007 A failing command | Exit status, retained stderr lines, redaction, cleanup and timeout |
| 2 | 34-02.2 | CFG-007 No shell / Not for embeddings | Literal argv, absent marker, CLI exit and complete diagnostic, concurrency and defaults |
| 2 | 34-03.1 | CFG-008 Classify through a command / Out of range and CFG-007 A wrapped reply | Billing passage and delimiters, probability boundaries, wrapped 0.4, one correction and following item |
| 2 | 34-03.2 | CFG-009 A verdict / A bad verdict | Versioned rubric, real statement and texts, verdict and reason, rejection and recovery on both adapters |

## Test setup and cadence

34-01 creates tests/test_command_provider.py with a synthetic temporary child launched by the current Python interpreter. 34-03 creates tests/test_role_contracts.py and uses the existing openai_transport fixture plus a real local test child. Keep all model requests offline and all generated files in disposable directories. 34-02 and 34-04 extend existing CLI and README coverage. Start each task with a failing behavioral assertion. Run the exact focused command in its plan after the change, then run `uv run --offline --frozen pytest` and `uv run --offline --frozen ruff check .` after each wave. Retry counts count model replies separately from HTTP format negotiation.

## Source audit

The roadmap goal and OpenSpec task group 3 map to the eight tasks above. 34-01 and 34-02 own command execution, validation and resource handling from the research responsibility map. 34-03 owns role prompts and results. 34-04 owns the two documented integrations. The phase has no CONTEXT.md decisions or deferred items. The plans reuse the Phase 33 HTTP fixture, format cache, diagnostics and offline validator. They introduce no package installation.

## Execution evidence

Wave 1 passed 1,016 default tests and Ruff. After wave 2, `uv run pytest` passed 1,075 tests with four model tests deselected. The separate cache-only run, `uv run pytest -m model`, passed all four. `uv run ruff check .` passed. Each plan summary records its focused tests and commits.
