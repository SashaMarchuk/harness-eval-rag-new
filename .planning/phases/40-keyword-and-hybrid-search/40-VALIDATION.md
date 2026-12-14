---
phase: "40"
slug: "keyword-and-hybrid-search"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-14"
---

# Phase 40 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> The requirement → test map is in `40-RESEARCH.md` § Validation Architecture; the planner fills the per-task map below.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ≥ 8 (`addopts = "-m 'not model'"`, offline `hash` embedder) |
| **Config file** | `pyproject.toml` |
| **Quick run command** | `uv run pytest tests/test_find.py tests/test_cli_find.py tests/test_cli_show.py tests/test_cli_semantic.py tests/test_config_docs.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~120 seconds (baseline 2005 passed) |

---

## Sampling Rate

- **After every task commit:** Run the quick run command
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| (filled from PLAN.md tasks) | | | | | | | | | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_find.py` — fusion, BM25, SEM-002 scenarios
- [ ] `tests/test_cli_find.py` — SEM-004 and the openai model-mismatch scenario
- [ ] `tests/test_cli_show.py` — SEM-005
- [ ] Shared helpers for a two-collection build and a duplicate pair

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
