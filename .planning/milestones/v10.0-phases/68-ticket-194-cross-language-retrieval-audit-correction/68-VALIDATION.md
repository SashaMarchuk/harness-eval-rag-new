---
phase: "68"
slug: ticket-194-cross-language-retrieval-audit-correction
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-27"
---

# Phase 68 — Validation strategy

Use pytest with the default marker selection in `pyproject.toml`. Record elapsed time during execution. Run the focused check after each change and the full suite after the wave.

| Check | Reference | Command or evidence | Status |
|---|---|---|---|
| Evidence alignment | BEN-001 | `uv run --offline pytest tests/test_benchmark.py::test_valid_gold` | Existing |
| Scoring | BEN-003 | `uv run --offline pytest tests/test_retrieval_eval.py` | Existing |
| Regression | BEN-001, BEN-003 | `uv run --offline pytest tests/test_cross_language.py` | Add in tracer |
| Candidate measurements | BEN-004, D5 | Area commands and per-question JSON | Manual CPU |
| Decisions | BEN-005, D4 | Area comparison commands and report diff | Manual review |
| Final checks | Ticket 194 | `uv run --offline pytest`, `uv run --offline ruff check .`, `openspec validate --all --strict` | Pending |

## Wave 0

Use the existing test infrastructure. Capture the focused test output before and after any correction. Record the first differing value and the source of the expected value.

## Sign-off

- [ ] Link each task to its execution evidence.
- [ ] Verify manual results against the original question IDs.
- [ ] Record elapsed times and final command outcomes.
- [ ] Confirm coverage before setting `nyquist_compliant: true`.
