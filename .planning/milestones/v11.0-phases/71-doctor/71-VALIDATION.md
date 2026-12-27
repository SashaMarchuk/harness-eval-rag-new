---
phase: "71"
slug: "doctor"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-27"
---

# Phase 71 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest |
| **Config file** | pyproject.toml |
| **Quick run command** | `uv run pytest tests/test_cli_doctor.py tests/test_cli_config.py` |
| **Full suite command** | `uv run pytest` |
| **Estimated runtime** | Measure during execution |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_cli_doctor.py tests/test_cli_config.py`
- **After every plan wave:** Run `uv run pytest`
- **Before `$gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 600 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 71-01-01 | 01 | 1 | ONB-002 | T-71-01 | Unknown key and healthy setup | CLI | `uv run pytest tests/test_cli_doctor.py` | W0 | pending |
| 71-01-02 | 01 | 1 | ONB-002 | T-71-03 | Unreachable provider and transport counts | CLI | `uv run pytest tests/test_cli_doctor.py` | W0 | pending |
| 71-01-03 | 01 | 1 | ONB-002 | T-71-01 | Usage errors and regression checks | CLI | `uv run pytest tests/test_cli_doctor.py` | W0 | pending |
## Wave 0 Requirements

- [ ] Create tests/test_cli_doctor.py in task 1 using existing offline fixtures.

## Manual-Only Verifications

Repeat the three automated scenarios via the installed CLI with temporary synthetic data. Consult the run model-cache.md before any cached model use.

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 600s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
