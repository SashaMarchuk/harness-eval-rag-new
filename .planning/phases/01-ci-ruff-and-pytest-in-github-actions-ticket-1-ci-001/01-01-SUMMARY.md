---
phase: 01-ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001
plan: 01
subsystem: infra
tags: [github-actions, ci, ruff, pytest, uv]
requires: []
provides:
  - GitHub Actions workflow CI (job check) that runs uv sync --locked, ruff and pytest on push to main and on every pull request
  - Standard-library shape tests for the workflow (7 tests)
affects: []
actuals:
  tokens: 1523
  tasks: 3
  commits: 3
plan_head_before: a25b80ad6dc240b0a1911262f786500a4d09eb67
plan_head_after: 23babc93a8d2af78a9809f7f51536d6800f60bfd
tech-stack:
  added: []
  patterns:
    - "Workflow shape tests read the YAML as text (re + pathlib), no YAML parser"
    - "Actions pinned by full commit SHA with a version comment"
key-files:
  created:
    - .github/workflows/ci.yml
    - tests/test_ci_workflow.py
  modified: []
key-decisions:
  - "Shape tests use the standard library only (no PyYAML), so pyproject.toml and uv.lock stay unchanged"
  - "One job, one Python version (3.11), ubuntu-latest, no matrix, no concurrency group"
  - "actions/checkout and astral-sh/setup-uv pinned by SHA; token is contents: read; persist-credentials: false"
requirements-completed: [CI-001]
status: complete
duration: 5min
completed: 2026-12-06
---

# Phase 1 Plan 01: CI with ruff and pytest Summary

GitHub Actions workflow `CI` (job `check`) that runs `uv sync --locked`, `uv run ruff check .` and `uv run pytest` on every push to main and every pull request, with SHA-pinned first-party actions, a read-only token and seven local shape tests.

## What was built

- `.github/workflows/ci.yml`: triggers `push` (branches `[main]`) and `pull_request` (no filter). Steps in order: checkout, setup-uv (Python 3.11), `Sync dependencies`, `Ruff`, `Pytest`. Top-level `permissions: contents: read`, `timeout-minutes: 10`.
- `tests/test_ci_workflow.py`: 7 tests, standard library only.
  - Task 1: `test_triggers_push_main_and_pull_request`, `test_pytest_step_runs_pytest`, `test_failures_are_not_swallowed`
  - Task 2: `test_ruff_step_runs_ruff_check`, `test_steps_run_in_order`
  - Task 3: `test_token_is_read_only`, `test_only_pinned_first_party_actions`

## Task commits

| Task | Name | Commit |
|------|------|--------|
| 1 | Tracer: workflow with pytest step and 3 shape tests | 250dabe |
| 2 | Ruff step, ruff and order tests | 19bd6fd |
| 3 | Token and action-pin guard tests | 23babc9 |

## CI-001 comparison

The requirement text is in `openspec/changes/add-search-core/specs/ci/spec.md` (not restated here).

| Spec lines | Evidence | Status |
|------------|----------|--------|
| Line 4 (requirement CI-001: ruff check and pytest on every push to main and every pull request; run fails when either command fails) | `ci.yml` lines 3-6: `push` with `branches: [main]` and bare `pull_request`. `ci.yml` lines 24-27: steps `Ruff` (`uv run ruff check .`) and `Pytest` (`uv run pytest`), no `if:`, no `continue-on-error`, no `\|\|`. Tests: `test_triggers_push_main_and_pull_request`, `test_ruff_step_runs_ruff_check`, `test_pytest_step_runs_pytest`, `test_failures_are_not_swallowed`, `test_steps_run_in_order` (all pass). Commands: `uv sync --locked && uv run ruff check . && uv run pytest` exit 0; `actionlint .github/workflows/ci.yml` exit 0, no output. Temp copy with an unused import: `uv run ruff check .` exit 1 with F401. Temp copy with `\|\| true` added to the pytest line: `test_failures_are_not_swallowed` goes red. | Local: pass. Live run on push to main: pending (check B). Live run on a PR: pending (check A). Live red run on a ruff error: pending (check D). |
| Lines 6-8 (scenario: a pull request with a failing test makes the CI run fail) | Temp copy with `assert 1 == 2` test: `uv run pytest` exit 1, output "1 failed, 4 passed". The workflow runs exactly `uv run pytest` after `uv sync --locked` and tolerates no failure (tests above). | Local equivalent: pass. Live red run on a PR: pending (check C). |

## Live verification (after push)

All four checks need a push or PR. This run did not push. Status: pending.

| Check | Command | Expected | Status |
|-------|---------|----------|--------|
| A | After the engine opens the PR: `gh pr checks PR_NUMBER` | Row for job `check` of workflow `CI` with status pass (ticket checks 2 and 5) | pending |
| B | After the PR is merged: `gh run list --workflow ci.yml --branch main --event push --limit 1` | One run for the merge commit on main, conclusion success (ticket check 1) | pending |
| C | Throwaway PR (never merged) that adds a test asserting `1 == 2`, then `gh pr checks PR_NUMBER`; close the PR and delete its branch | Job `check` has status fail, log shows the Pytest step failed (ticket check 4) | pending |
| D | Throwaway PR (never merged) that adds an unused import under `src/mnv`, then `gh pr checks PR_NUMBER`; close the PR and delete its branch | Job `check` has status fail, log shows the Ruff step failed with F401 (ticket check 3) | pending |

## Deviations from Plan

None - plan executed exactly as written. Two small test-code line-length edits were made during Task 1 so the file stays within 100 columns (ruff line-length); no behaviour changed.

In the Task 1 mutation proof (`|| true` on the pytest line), two tests go red (`test_failures_are_not_swallowed` and `test_pytest_step_runs_pytest`). The plan's required test is red, so the check passes as written.

## Decisions Made

- Shape tests read the workflow as text, no PyYAML (plan assumption A1). The workflow must stay in block style.
- No concurrency group is set (backstop truth); runs are independent.

## Known Stubs

None.

## Threat Flags

None. No new surface beyond the plan's threat model (T-01-01 to T-01-08 are mitigated and guarded by tests).

## Verification results

- `uv sync --locked && uv run ruff check . && uv run pytest`: exit 0 ("All checks passed!", 8 passed: 7 workflow tests plus `tests/test_package.py`).
- `actionlint .github/workflows/ci.yml`: exit 0, no output.
- `git diff --exit-code 5a9f324 -- pyproject.toml uv.lock`: exit 0.
- `git diff --stat 5a9f324 -- .github tests`: only `.github/workflows/ci.yml` and `tests/test_ci_workflow.py`.
- Nothing was pushed. No PR was opened. `openspec/` untouched.

## Self-Check: PASSED

- FOUND: `.github/workflows/ci.yml`, `tests/test_ci_workflow.py`
- FOUND commits: 250dabe, 19bd6fd, 23babc9
