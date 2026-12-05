---
phase: "9"
slug: "chunking-skip-utterances-with-empty-text-ticket-7-ing-003"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 |
| **Config file** | pyproject.toml (`[tool.pytest.ini_options] testpaths = ["tests"]`) |
| **Quick run command** | `uv run pytest tests/test_chunking.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~2 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_chunking.py -q`
- **After every plan wave:** Run `uv run pytest && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 5 seconds

---

## Per-Task Verification Map

Filled in from the PLAN.md tasks (planner output). Acceptance-criterion map from research:

| AC | Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|----|-------------|----------|-----------|-------------------|-------------|--------|
| AC1 | ING-003 | Empty or whitespace-only utterance yields no chunk and adds no speaker, start time or text to a neighbour; all-blank input gives `[]` | unit (synthetic `U`) | `uv run pytest tests/test_chunking.py -q -k "blank or empty or skipped"` | ❌ W0 | ⬜ pending |
| AC2 | ING-003 | Weekly sync chunked with the real .txt reader: meeting id `2026-11-03-weekly-sync`, at least one speaker, a start time on every chunk | scenario | `uv run pytest tests/test_chunking.py -q -k weekly_sync` | ❌ W0 | ⬜ pending |
| AC3 | ING-003 | No other ING-003 behaviour changes; existing tests unchanged and green | regression | `uv run pytest && uv run ruff check .` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_chunking.py` — new skip tests (AC1)
- [ ] `tests/test_chunking.py` — `test_weekly_sync_is_chunked` (AC2)

Existing infrastructure (pytest, ruff, sample data) covers everything else.

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 5s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
