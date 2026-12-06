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

Filled by the planner from 16-RESEARCH.md "Validation Architecture" (Phase Requirements -> Test Map), using the task IDs of 16-01-PLAN.md. Every PRC-001 row there maps to a task with an `<automated>` command. The expected counts were measured on a planning-time prototype of each task. Two research filters changed. Research `-k main` is replaced: exit codes 0 and 1 are proven by `-k e2e`, and exit code 2 by `-k non_pull_request`. Research `-k template` is scoped to `tests/test_pr_media_workflow.py`, because in the check file it also selects three glob cases whose ids contain "templates". A `-k` filter that selects nothing exits 5, which counts as a failure.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 16-01-01 | 01 | 1 | PRC-001 | T-16-01 | Script run as the workflow runs it: UI PR without media exits 1 and lists files under a PRC-001 line; with media exits 0; non-UI PR exits 0; repo left clean | e2e (subprocess, tmp git repo) | `uv run pytest tests/test_pr_media_check.py -q -k e2e` (3 passed) | ❌ created test-first in Task 1 | ⬜ pending |
| 16-01-01 | 01 | 1 | PRC-001 | — | Path list `UI_PATH_GLOBS`: every glob matches root and nested paths; near misses do not | unit (parametrized) | `uv run pytest tests/test_pr_media_check.py -q -k globs` (19 passed) | ❌ Task 1 | ⬜ pending |
| 16-01-01 | 01 | 1 | PRC-001 | — | No UI path: pass with or without media | unit | `uv run pytest tests/test_pr_media_check.py -q -k no_ui` (2 passed) | ❌ Task 1 | ⬜ pending |
| 16-01-01 | 01 | 1 | PRC-001 | — | UI path without media: message cites PRC-001 and lists only the UI files | unit | `uv run pytest tests/test_pr_media_check.py -q -k ui_without_media` (1 passed) | ❌ Task 1 | ⬜ pending |
| 16-01-01 | 01 | 1 | PRC-001 | — | Each media form counts: md image, img/video tag, user-attachments, legacy upload URL, URL or link target ending in a media extension (`?raw=true`, relative) | unit (parametrized) | `uv run pytest tests/test_pr_media_check.py -q -k media_forms` (13 passed) | ❌ Task 1 | ⬜ pending |
| 16-01-01 | 01 | 1 | PRC-001 | — | None / empty body, prose filename, page link, empty image target, non-media upload do not count | unit (parametrized) | `uv run pytest tests/test_pr_media_check.py -q -k non_media` (8 passed) | ❌ Task 1 | ⬜ pending |
| 16-01-01 | 01 | 1 | PRC-001 | T-16-04 | Non-SHA base/head rejected before git runs | unit (parametrized) | `uv run pytest tests/test_pr_media_check.py -q -k non_sha` (5 passed) | ❌ Task 1 | ⬜ pending |
| 16-01-01 | 01 | 1 | PRC-001 | T-16-02 | Nine hostile bodies each finish under 2.0 s (measured at most 0.05 s) | unit (timed) | `uv run pytest tests/test_pr_media_check.py -q -k stress` (9 passed) | ❌ Task 1 | ⬜ pending |
| 16-01-01 | 01 | 1 | PRC-001 | T-16-01, T-16-03, T-16-07, T-16-SC | Workflow: only `pull_request` with 4 types, no filter, `contents: read`, one SHA-pinned checkout, no expression in `run:`, concurrency per PR, no UI glob repeated | shape (text, stdlib) | `uv run pytest tests/test_pr_media_workflow.py -q -k test_workflow_` (6 passed; a bare `-k workflow` also matches the module name) | ❌ Task 1 | ⬜ pending |
| 16-01-02 | 01 | 1 | PRC-001 | — | Media inside HTML comments, fenced or inline code does not count; media after them counts (LF and CRLF) | unit (parametrized) | `uv run pytest tests/test_pr_media_check.py -q -k comment_or_code` (11 passed) | ❌ Task 2 | ⬜ pending |
| 16-01-02 | 01 | 1 | PRC-001 | — | Rename and delete of a UI file count (old and new path) | integration (tmp git repo, no network) | `uv run pytest tests/test_pr_media_check.py -q -k "rename or delete"` (2 passed) | ❌ Task 2 | ⬜ pending |
| 16-01-02 | 01 | 1 | PRC-001 | — | Non-pull_request event exits 2 loudly | unit | `uv run pytest tests/test_pr_media_check.py -q -k non_pull_request` (1 passed) | ❌ Task 2 | ⬜ pending |
| 16-01-02 | 01 | 1 | PRC-001 | T-16-05 | Control characters in printed paths become `?`; no log line starts with `::` | unit | `uv run pytest tests/test_pr_media_check.py -q -k inject` (1 passed) | ❌ Task 2 | ⬜ pending |
| 16-01-03 | 01 | 1 | PRC-001 | — | Template has `## Screenshots / video`; unedited template fails a UI PR, passes a non-UI PR | shape + unit | `uv run pytest tests/test_pr_media_workflow.py -q -k template` (2 passed) | ❌ Task 3 | ⬜ pending |
| 16-01-03 | 01 | 1 | PRC-001 | — | CLAUDE.md has one PRC-001 rule bullet under `## Rules` | shape | `uv run pytest tests/test_pr_media_workflow.py -q -k claude_md` (1 passed) | ❌ Task 3 | ⬜ pending |
| 16-01-03 | 01 | 1 | CI-001 (regression) | — | `ci.yml` unchanged, its shape tests pass unedited | existing | `uv run pytest tests/test_ci_workflow.py -q` (7 passed) | ✅ exists | ⬜ pending |
| 16-01-03 | 01 | 1 | PRC-001 | — | Full suite and lint green (N + 83 passed; 241 at planning time) | full | `uv run pytest -q && uv run ruff check .` | ✅ exists | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

No separate Wave 0 plan. Each test file is written first, inside the task that adds the code it tests (red run recorded in the SUMMARY), so no `<automated>` command points at a missing file.

- [ ] `tests/test_pr_media_check.py`: logic and e2e, UI detection, media detection, exit codes, SHA check, stress (Task 1); comments and code, rename and delete, exit 2, log injection (Task 2)
- [ ] `tests/test_pr_media_workflow.py`: workflow shape (Task 1); PR template and CLAUDE.md rule (Task 3)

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
