---
phase: "20"
slug: "mnv-search-limit-n-option-ticket-38-srch-002"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 20 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (>=8, dev dependency group) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_cli_search.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_cli_search.py -q`
- **After every plan wave:** Run `uv run pytest && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

Filled by the planner per task (see 20-01-PLAN.md). Selector counts were measured on a scratch prototype of the plan.

| Task | Behavior | Requirement | Test Type | Automated Command | Expected | Status |
|------|----------|-------------|-----------|-------------------|----------|--------|
| 20-01 T1 | `--limit 1` prints exactly one result, equal to the first of `mnv search "the"` | SRCH-002 | integration | `uv run pytest tests/test_cli_search.py -q -k limit_one` | 1 passed | ⬜ pending |
| 20-01 T2 | No `--limit` prints exactly 5 of 25 matches; values 1..20 each print exactly N; `05` is accepted as 5 | SRCH-002 | integration | `uv run pytest tests/test_cli_search.py -q -k "without_limit or at_most_n or leading_zero"` | 22 passed | ⬜ pending |
| 20-01 T3 | `0`, `21`, `abc`, `2.5` (plus `-1`, empty, `+5`, ` 5`, `1_0`, U+0665) → usage error on stderr, no stdout, exit 2; a bad limit is rejected before the index is read | SRCH-002 | integration | `uv run pytest tests/test_cli_search.py -q -k bad_limit` | 11 passed | ⬜ pending |
| 20-01 T3 | SRCH-001 output unchanged; existing tests byte-identical | SRCH-001 | existing tests | `uv run pytest -q && uv run ruff check .` | 0 failed (441 passed at 31e903c); All checks passed! | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements.

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
