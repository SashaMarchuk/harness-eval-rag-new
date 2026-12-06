---
phase: "11"
slug: "search-output-strip-terminal-control-characters-ticket-16-srch-001"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 11 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options] testpaths = ["tests"]`) |
| **Quick run command** | `uv run pytest tests/test_cli_search.py tests/test_search.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check . && test ! -e index` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_cli_search.py tests/test_search.py -q && uv run ruff check .`
- **After every plan wave:** Run `uv run pytest && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green and `test ! -e index`
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 11-01-01 | 01 | 1 | SRCH-001 | — | N/A (gate: ticket 6 code present, else BLOCKED) | gate | `grep -q "def format_hit" src/mnv/search.py && test -f tests/test_cli_search.py` | ❌ W0 (needs ticket 6) | ⬜ pending |
| 11-01-02 | 01 | 1 | SRCH-001 | T-11-01 | No Cc character in printed snippet, speaker or meeting id; spaces kept | integration | `uv run pytest tests/test_cli_search.py -k control_characters -q` | ❌ W0 | ⬜ pending |
| 11-01-03 | 01 | 1 | SRCH-001 | — | Existing SRCH-001 / IDX-001 behaviour unchanged | regression | `uv run pytest && uv run ruff check . && test ! -e index` | ✅ after gate | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Gate: ticket 6 code (`src/mnv/search.py` with `format_hit`, `tests/test_cli_search.py`) is on this branch; otherwise BLOCKED, no cross-branch merge.
- Existing infrastructure covers all phase requirements otherwise; the single new test goes in `tests/test_cli_search.py`.

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
