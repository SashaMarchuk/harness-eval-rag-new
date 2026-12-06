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

Filled by the planner per task (see 20-01-PLAN.md). Requirement map from research:

| Behavior | Requirement | Test Type | Automated Command | File Exists | Status |
|----------|-------------|-----------|-------------------|-------------|--------|
| `--limit 1` prints exactly one result, equal to the first of `mnv search "the"` | SRCH-002 | integration | `uv run pytest tests/test_cli_search.py -k limit_one -q` | ✅ (new test) | ⬜ pending |
| No `--limit` prints at most 5 | SRCH-002 | integration | `uv run pytest tests/test_cli_search.py -k without_limit -q` | ✅ (new test) | ⬜ pending |
| Values 1..20 accepted | SRCH-002 | integration | `uv run pytest tests/test_cli_search.py -k limit_prints_at_most_n -q` | ✅ (new test) | ⬜ pending |
| `0`, `21`, `abc`, `2.5` → usage error on stderr, no stdout, non-zero exit | SRCH-002 | integration | `uv run pytest tests/test_cli_search.py -k bad_limit -q` | ✅ (new test) | ⬜ pending |
| SRCH-001 output unchanged | SRCH-001 | existing tests | `uv run pytest tests/test_cli_search.py tests/test_search.py -q` | ✅ | ⬜ pending |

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
