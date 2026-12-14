---
phase: "41"
slug: "close-milestone-v7-0-ticket-111"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-15"
---

# Phase 41 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. The check IDs and the check script are in [41-RESEARCH.md](41-RESEARCH.md#validation-architecture).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (via `uv run`), ruff, openspec CLI 1.16.0 |
| **Config file** | `pyproject.toml` |
| **Quick run command** | `uv run pytest -q tests/test_no_local_paths.py tests/test_eval.py tests/test_config_docs.py` |
| **Full suite command** | `uv run ruff check . && uv run pytest -q` |
| **Estimated runtime** | ~180 seconds |

---

## Sampling Rate

- **After every task commit:** Run the quick run command and the check IDs the task owns
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite and the whole check script must be green
- **Max feedback latency:** 180 seconds

---

## Per-Task Verification Map

Filled by the planner per task, using the check IDs 1a–9 of 41-RESEARCH.md.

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
- [ ] Feedback latency < 180s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
