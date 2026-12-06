---
phase: "16"
slug: "pr-screenshots-template-ci-media-check-agent-rule-ticket-25"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 16 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >= 8 (dev group); ruff |
| **Config file** | pyproject.toml `[tool.pytest.ini_options]` (unchanged) |
| **Quick run command** | `uv run pytest tests/test_pr_media_check.py tests/test_pr_media_workflow.py tests/test_ci_workflow.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run the quick run command
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green and `git diff main -- .github/workflows/ci.yml` empty
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

Filled by the planner from 16-RESEARCH.md "Validation Architecture" (Phase Requirements -> Test Map). Every PRC-001 row there maps to a task with an `<automated>` command.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 16-01-xx | 01 | 1 | PRC-001 | — | PR body read from event file, never `${{ }}` in `run:` | unit + shape | `uv run pytest tests/test_pr_media_check.py tests/test_pr_media_workflow.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_pr_media_check.py` — logic: UI detection, media detection, main() exit codes, rename/delete, stress
- [ ] `tests/test_pr_media_workflow.py` — workflow shape, PR template, CLAUDE.md rule

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Check runs on GitHub on `edited` and shows red/green | PRC-001 | Needs a live PR; no network in tests | Owner opens the PR; non-UI PR shows the check green |
| Make the check required in branch protection | PRC-001 | Owner-only GitHub setting | Owner adds `PR media / media` as a required check |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
