---
phase: 16-pr-screenshots-template-ci-media-check-agent-rule-ticket-25
plan: 01
subsystem: ci
tags: [github-actions, pr-template, python-stdlib, regex, pytest]

requires:
  - phase: 01-ci
    provides: pinned actions/checkout SHA, read-only token pattern, text-based workflow shape tests
provides:
  - PR media check (PRC-001): .github/scripts/check_pr_media.py and .github/workflows/pr-media.yml
  - PR template with a "Screenshots / video" section
  - One CLAUDE.md rule for agents
affects: [web phases of milestone v2.0 (UI_PATH_GLOBS must follow the real web module name)]

plan_head_before: 3f931fa067bd332dd392c866bcc0d3db919e788d
plan_head_after: 8d8c10d4a36b298fb1e694c4acad3b3122582418

actuals:
  tokens: 5400
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Scripts under .github/scripts load in tests through importlib.util.spec_from_file_location"
    - "Untrusted PR body is read from the event file inside Python, never through a shell expression"

key-files:
  created:
    - .github/scripts/check_pr_media.py
    - .github/workflows/pr-media.yml
    - .github/pull_request_template.md
    - tests/test_pr_media_check.py
    - tests/test_pr_media_workflow.py
  modified:
    - CLAUDE.md

key-decisions:
  - "A-DEL (assumption): a deleted or renamed UI file makes the PR a UI PR (git diff --no-renames). The owner confirms this on the PR."
  - "A-WEB (assumption): the web module is src/mnv/web.py or the package src/mnv/web/. The later web phase must keep these two UI_PATH_GLOBS entries in sync with the real module name. An API route in that module counts as UI (accepted false positive, owner decision O3)."
  - "Separate workflow file, so ci.yml and its pinned shape tests stay unchanged"

patterns-established:
  - "One UI path list: UI_PATH_GLOBS in check_pr_media.py only; the workflow has no paths filter"

requirements-completed: [PRC-001]

coverage:
  - id: D1
    description: "A UI PR without a screenshot or video in its description fails the check; with media or without UI paths it passes (PRC-001 scenario, end to end as a subprocess)"
    requirement: PRC-001
    verification:
      - kind: e2e
        ref: "tests/test_pr_media_check.py -k e2e (3 passed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Media detection and UI globs: all media forms, non-media forms, comments and code ignored, rename and delete, hostile bodies, log injection, SHA validation"
    requirement: PRC-001
    verification:
      - kind: unit
        ref: "tests/test_pr_media_check.py (74 passed)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Workflow shape: pull_request edits and pushes only, read-only token, one pinned checkout, no expression in run line, no UI path list repeated"
    requirement: PRC-001
    verification:
      - kind: unit
        ref: "tests/test_pr_media_workflow.py -k test_workflow_ (6 passed)"
        status: pass
    human_judgment: false
  - id: D4
    description: "PR template section and CLAUDE.md rule"
    requirement: PRC-001
    verification:
      - kind: unit
        ref: "tests/test_pr_media_workflow.py -k 'template or claude_md' (3 passed)"
        status: pass
    human_judgment: false
  - id: D5
    description: "The check runs live on GitHub (template pick-up, python3 on the runner, base and head SHAs present after a full checkout)"
    requirement: PRC-001
    verification: []
    human_judgment: true
    rationale: "Needs a pushed PR on GitHub; this run does not push. Assumptions A1, A6 and A13 are proved by the first live PR."

duration: 8min
completed: 2026-12-06
status: complete
---

# Phase 16 Plan 01: PR screenshots (PRC-001) Summary

**A stdlib-only PR media check fails any PR that changes a UI path (one list, `UI_PATH_GLOBS`) when its description has no screenshot or video, wired by a read-only `pr-media.yml` workflow, a PR template section and one CLAUDE.md rule.**

## Performance

- **Duration:** about 8 min
- **Started:** 2026-12-06T04:41Z (approximate)
- **Completed:** 2026-12-06T04:48Z
- **Tasks:** 3 (1 tracer, 2 auto, all TDD)
- **Files:** 6 changed outside `.planning/` (5 created, 1 modified), 608 lines added

## Accomplishments

- Tracer: the script, run as a subprocess the way the workflow runs it, exits 1 with a PRC-001 message and the UI file list for a UI PR with a null body, and exits 0 with `pr-media: ok` for the same PR with a screenshot and for a non-UI PR.
- Hostile and tricky input: comments, fenced code and inline code do not count as media (also with CRLF); renamed and deleted UI files count; a wrong event exits 2; bad SHAs raise before git runs; control characters in printed file names become `?`; nine hostile ~70k-character bodies finish in about 0.05 s in total.
- PR template with `## Screenshots / video` (placeholders only inside HTML comments, so the unedited template fails a UI PR) and one `- ` rule line in the CLAUDE.md `## Rules` section.

## Task Commits

1. **Task 1 (tracer): script, workflow, tests end to end** - `ad17183` (feat)
2. **Task 2: tricky and hostile PRs** - `9d7044c` (feat)
3. **Task 3: PR template and CLAUDE.md rule** - `8d8c10d` (feat)

Each task was test first. One commit per task, as the plan requires (no separate RED commit).

## TDD evidence

- BASE = `3f931fa`; N = 158 passed at BASE.
- Task 1 RED: `uv run pytest tests/test_pr_media_check.py tests/test_pr_media_workflow.py -q` gave `2 errors in 0.07s` (collection errors, the script did not exist). GREEN: 72 passed with `tests/test_ci_workflow.py` (65 new + 7).
- Task 2 RED: `10 failed, 64 passed` in `tests/test_pr_media_check.py`. The 10: the 7 `test_media_in_comment_or_code_does_not_count` cases, `test_rename_out_of_ui_reports_old_and_new_path`, `test_main_rejects_non_pull_request_event`, `test_file_names_cannot_inject_workflow_commands`. GREEN: 74 passed in that file, 87 with the other two files.
- Task 3 RED: `3 failed, 6 deselected` (`-k "template or claude_md"`). GREEN: full suite `241 passed` (N + 83), `uv run ruff check .` prints `All checks passed!`.

## Files Created/Modified

- `.github/scripts/check_pr_media.py` - the check: `UI_PATH_GLOBS`, glob translator, media detection, git changed-file list, CLI exit codes 0/1/2
- `.github/workflows/pr-media.yml` - workflow "PR media", job `media`, `pull_request` opened/edited/synchronize/reopened, `contents: read`
- `.github/pull_request_template.md` - template with the media section
- `CLAUDE.md` - one added line in `## Rules` (PRC-001)
- `tests/test_pr_media_check.py` - 74 items: e2e, globs, media forms, comments and code, rename/delete, exit codes, SHA, stress, injection
- `tests/test_pr_media_workflow.py` - 9 tests: workflow shape, template, CLAUDE.md rule

## Decisions Made

See `key-decisions`. The two assumptions A-DEL and A-WEB are recorded for the owner to confirm on the PR.

## Deviations from Plan

### Auto-fixed Issues

None - plan executed exactly as written.

### Notes (not plan deviations)

- The commit trailer follows the run instruction (`Co-Authored-By: Claude Opus 5.5`). The harness attribution reminder names a different model line; the run instruction was followed for all three task commits.
- The `PLAN_START` time was not recorded at the very start, so the duration is an estimate.

**Total deviations:** 0.

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None. No new network endpoint, auth path or schema. The script reads a local event file and runs local git; the workflow uses `contents: read` and no `${{ }}` in any run line. Threat T-16-06 (a PR runs its own copy of the script) stays accepted: `.github/**` is reviewed by the owner.

## Assumptions and follow-ups for the owner

- A-DEL and A-WEB: see `key-decisions`.
- A1 (runner `python3` is 3.11 or newer), A6 (GitHub picks up the template) and A13 (base and head SHAs exist after `fetch-depth: 0`) are proved only by the first live PR. A13 fallback: if the job log shows `fatal: bad revision`, change `changed_paths` to diff `HEAD^1` against `HEAD` and set `fetch-depth: 2`.
- On the PR: check that "PR media / media" shows green (this PR has no UI path). Optionally open a throwaway PR that touches a `.html` file to see the red status, then edit the description to see it turn green.
- In branch protection, mark "PR media / media" as required if merging should be blocked.
- New-ticket ideas, out of scope here: check that a linked committed image exists; handle an img or video tag with a nested `source` element that has a relative path.

## Next Phase Readiness

Plan 16-01 is the only plan of phase 16. Phase complete, ready for verification. After the milestone PR is merged: `openspec archive add-web-ui --yes` (per CLAUDE.md).

## Self-Check: PASSED

- Files exist: all six files listed under key-files (checked with `[ -f ]`).
- Commits `ad17183`, `9d7044c`, `8d8c10d` are ancestors of HEAD.
- `git diff 931b4ff HEAD -- .github/workflows/ci.yml` is empty; `ci.yml`, `tests/test_ci_workflow.py`, `pyproject.toml`, `uv.lock`, `openspec/`, `src/`, `data/`, `.harness/` have no diff since BASE.
- `uv run pytest` 241 passed; `uv run ruff check .` clean.
