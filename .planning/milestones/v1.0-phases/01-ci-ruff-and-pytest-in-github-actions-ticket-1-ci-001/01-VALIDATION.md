---
phase: "1"
slug: "ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 (dev group in pyproject.toml) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options] testpaths = ["tests"]`) |
| **Quick run command** | `uv run pytest tests/test_ci_workflow.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~2 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_ci_workflow.py -q`
- **After every plan wave:** Run `uv run pytest && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

Filled by the planner per task; see PLAN.md `<verify>` blocks. Requirement for every task: CI-001.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 1-01-xx | 01 | 1 | CI-001 | see PLAN threat_model | read-only token, pinned actions | unit (workflow text) | `uv run pytest tests/test_ci_workflow.py -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_ci_workflow.py` — workflow-shape tests for CI-001 (triggers, ruff and pytest steps, no swallowed failures)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Workflow actually starts on a PR and goes green | CI-001 | Workers may not push or open PRs; only the engine can | After the engine opens the PR, check `gh pr checks` shows the CI run and it passes |
| Workflow actually starts on push to main | CI-001 | Needs a merge to main | After merge, check the Actions tab for a run on `main` |
| Red run on a PR with a failing test or lint error | CI-001 | Needs a throwaway pushed PR | Optional live check; local proof is exit codes plus the no-`continue-on-error` test |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
