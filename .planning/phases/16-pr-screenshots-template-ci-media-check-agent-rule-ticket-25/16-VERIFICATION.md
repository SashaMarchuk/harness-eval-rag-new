---
phase: 16-pr-screenshots-template-ci-media-check-agent-rule-ticket-25
verified: 2026-12-06T04:55:15Z
status: human_needed
score: 15/16 must-haves verified
covered_files:
  - .github/pull_request_template.md
  - .github/scripts/check_pr_media.py
  - .github/workflows/pr-media.yml
  - .planning/phases/16-pr-screenshots-template-ci-media-check-agent-rule-ticket-25/16-01-PLAN.md
  - .planning/phases/16-pr-screenshots-template-ci-media-check-agent-rule-ticket-25/16-01-SUMMARY.md
  - CLAUDE.md
  - tests/test_pr_media_check.py
  - tests/test_pr_media_workflow.py
covered_digest: "v4:sha256:b966c99de277878baa52b866b496ba45f76d8e13f5b1bfdb53bbd1f6b8e87c8a"
behavior_unverified: 1
overrides_applied: 0
behavior_unverified_items:
  - truth: "The CI check re-runs when the PR description is edited, and a newer run cancels the older run of the same PR (ticket 25 item 3; plan truth 'Edge concurrency')"
    test: "On a real PR that changes a UI path, open it with no media, see the 'PR media' check fail, then edit the description to add a screenshot and save"
    expected: "A new 'PR media / media' run starts on the edit, passes with 'pr-media: ok', and any older in-flight run of the same PR is cancelled"
    why_human: "The trigger types and concurrency block are present and pinned by a text-shape test, but only GitHub Actions can show that an edit event really starts a run and cancels the stale one. No local test can exercise it"
coincidental_reliance_items:
  - truth: "The script runs in CI as written"
    reason: undeclared-precondition
    harden: "The workflow calls the runner's python3 with no setup-python step. The script uses possessive regex quantifiers ({2,}+, ++), which need Python 3.11+. ubuntu-latest ships 3.12 today, so it works, but nothing pins it. Pin a Python version (setup-python or a fixed runner image) if this ever drifts"
human_verification:
  - test: "Live GitHub run: open the phase 16 PR (no UI paths changed) and one test PR that changes src/mnv/templates/x.html without media; then edit the second PR's description to add a screenshot"
    expected: "The phase 16 PR shows 'PR media' passing with 'pr-media: ok'. The UI test PR fails, citing PRC-001 and listing the UI file, then passes after the description edit without a new push"
    why_human: "External service behavior (GitHub Actions edited-event trigger and concurrency cancel). Not runnable locally"
  - test: "Harness-opened PR: let the harness open a PR (it passes its own body, so the template is not applied) that touches a UI path"
    expected: "The 'PR media' check runs on it too (the PR must be opened with a user token, not the Actions GITHUB_TOKEN, or GitHub does not start workflows)"
    why_human: "Depends on how the harness authenticates when it opens PRs; outside this repo"
  - test: "Owner confirms assumption A-DEL (a deleted or renamed UI file makes the PR a UI PR)"
    expected: "Owner accepts or asks to change git diff --no-renames behaviour"
    why_human: "Recorded in 16-01-SUMMARY.md as an assumption the owner confirms on the PR"
  - test: "Owner confirms assumption A-WEB (the page-serving module is src/mnv/web.py or src/mnv/web/), and that an API route in that module counts as UI"
    expected: "Owner accepts. The later web phase must rename the two UI_PATH_GLOBS entries if the module gets another name"
    why_human: "No web module exists yet (src/mnv has only chunking, cli, index, ingest, search) and openspec/changes/add-web-ui/proposal.md names none. The glob is a placeholder"
  - test: "unverified-prohibition, human review recommended: 'MUST NOT go beyond the three owner pieces' (judgment tier)"
    expected: "Non-authoritative verifier verdict: HOLDS. One workflow, one job, one step; the script imports only json, os, re, subprocess, sys, html.parser; no network or API call; no PR comments or labels"
    why_human: "Judgment-tier prohibition; autonomous verdict is advisory only"
  - test: "unverified-prohibition, human review recommended: 'MUST NOT restate PRC-001 requirement text' (judgment tier)"
    expected: "Non-authoritative verifier verdict: HOLDS WITH A NOTE. CLAUDE.md:15 and the failure message (check_pr_media.py:128) cite PRC-001, copy no SHALL sentence and link no openspec/changes path; openspec/ has no diff. The template comment (pull_request_template.md:5) closely tracks the spec sentence and cites no ID. Ticket item 6 asks to 'follow PRC-001 wording' while the repo rule says never restate requirements; the owner decides whether this paraphrase is acceptable"
    why_human: "Judgment-tier prohibition; autonomous verdict is advisory only"
  - test: "Owner makes 'PR media / media' a required check in branch protection (16-VALIDATION.md manual-only item)"
    expected: "A failing media check blocks merge, not just shows red"
    why_human: "Owner-only GitHub setting; ticket 25 asks only that the check fails"
  - test: "unverified-prohibition, human review recommended: 'MUST NOT change any file outside the six planned files' and 'MUST NOT edit or weaken any existing test' (test tier, no wired test)"
    expected: "Verifier evidence: git diff --stat main...HEAD on ci.yml, openspec, src, data, pyproject.toml, uv.lock, tests/test_ci_workflow.py is empty; git diff --name-status main...HEAD -- tests shows only two added files (A). Holds now, but no test enforces it"
    why_human: "Test-tier prohibitions without wired enforcement are flagged fail-closed, never green"
---

# Phase 16: PR screenshots (template, CI media check, agent rule) Verification Report

**Phase Goal:** UI pull requests in this repo show the change (PRC-001): a PR template with a "Screenshots / video" section, a CI check that fails a UI PR (by changed path) whose description has no image or video, and one CLAUDE.md rule for agents.
**Verified:** 2026-12-06T04:55:15Z
**Status:** human_needed
**Re-verification:** No, initial verification

ROADMAP phase 16 has no success_criteria array. The contract used here is the
goal, the ticket 25 acceptance items 1-6, PRC-001
(openspec/changes/add-web-ui/specs/contributing/spec.md) and the 15 plan truths.

## Ticket 25 acceptance

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | Scope: this repo; every PR including harness-opened ones | VERIFIED (live run human) | .github/workflows/pr-media.yml:3-5 triggers on every `pull_request` (opened, edited, synchronize, reopened) with no paths/branches filter; test_workflow_runs_the_check_script_safely forbids filters. Harness PRs are covered by CI and by the CLAUDE.md rule; live run is a human item |
| 2 | PR template with "Screenshots / video" section | VERIFIED | .github/pull_request_template.md:4 `## Screenshots / video`; placeholders only inside comments (lines 5-6); test_template_has_screenshots_section, test_unedited_template_fails_ui_pr_and_passes_no_ui_pr pass; spot-check: unedited template body on index.html PR exits 1 |
| 3 | CI fails a UI PR with no image/video; re-runs on description edit; committed image linked from the description counts | VERIFIED logic / PRESENT_BEHAVIOR_UNVERIFIED re-run | check_pr_media.py:121-138 returns problems, main() exits 1 (line 166); `edited` in pr-media.yml:5. Spot-checks: relative `![search](docs/screens/search.png)` exits 0; blob URL `...s.png?raw=true` exits 0; drag-drop user-attachments URL exits 0; `<video src=...mp4>` exits 0. Re-run on edit needs GitHub |
| 4 | One CLAUDE.md rule for agents | VERIFIED | CLAUDE.md:15, a single `- ` bullet in ## Rules; `grep -c PRC-001 CLAUDE.md` = 1; CLAUDE.md diff +1/-0; test_claude_md_has_the_pr_media_rule passes |
| 5 | UI PRs by changed path; API/CLI-only not UI; path list in one place | VERIFIED | UI_PATH_GLOBS at check_pr_media.py:15-23 (templates, static, web.py, web/**, **/*.html, **/*.css, **/*.js). `git ls-files` outside .planning: only check_pr_media.py holds the globs; test_workflow_does_not_repeat_the_ui_path_list. Spot-checks: cli.py+README exit 0; search.py+tests exit 0. Web module name is a placeholder (human item A-WEB) |
| 6 | PRC-001 wording; tests for every change; pytest and ruff pass | VERIFIED | `uv run pytest -q` -> `260 passed in 0.99s`; `uv run ruff check .` -> `All checks passed!`; `actionlint .github/workflows/pr-media.yml` clean. CLAUDE.md:15 and the failure message (check_pr_media.py:128) cite PRC-001; the template (lines 5-6) follows the spec wording but cites no ID (`grep PRC-001 .github/pull_request_template.md` finds nothing). Every new file has tests (102 new tests) |

## Goal Achievement

### Observable Truths (plan must-haves)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | E2E tracer: subprocess run, UI PR null body exits 1; with screenshot prints `pr-media: ok`; CLI-only exits 0 | VERIFIED | `pytest -k e2e` 3 passed; my own spot-check script in a tmp git repo reproduced all three |
| 2 | Non-UI PRs pass with any body | VERIFIED | `-k no_ui` 2 collected/passed; spot-checks for cli.py, search.py, pyproject2.toml exit 0 |
| 3 | One path list, 7 globs, case-insensitive, `**/` matches root, `*` no slash, near misses rejected | VERIFIED | check_pr_media.py:15-46; `-k globs` 21 tests (plan said 19; +2 from review fix 6ff6a0e) |
| 4 | Media forms counted / non-media rejected | VERIFIED | check_pr_media.py:51-118; `-k media_forms` 17, `-k non_media` 15 (plan said 13/8; grown by review fix) |
| 5 | Comments and code ignored; real image after them counts | VERIFIED | _IGNORED at :71-77; `-k comment_or_code` 17; spot-check fenced image exits 1 |
| 6 | A-DEL: delete/rename counts as UI | VERIFIED (assumption to confirm) | :147 `--no-renames`; `-k "rename or delete"` 2 |
| 7 | Fail closed: non-PR event exit 2, bad SHA ValueError, git error raises | VERIFIED | :143-150, :159-162; `-k non_pull_request` 1, `-k non_sha` 5 |
| 8 | Workflow shape | VERIFIED (coincidental-reliance) | pr-media.yml:1-24; 6 workflow tests pass; actionlint clean. Relies on the runner's unpinned python3 being 3.11+ (see coincidental_reliance_items) |
| 9 | Template O2a | VERIFIED | template:4-6; 2 template tests pass |
| 10 | CLAUDE.md O2c | VERIFIED | CLAUDE.md:15; claude_md test passes |
| 11 | CI-001 untouched, suite green | VERIFIED | ci.yml and tests/test_ci_workflow.py have no diff; 260 passed = 158 base + 102 new (93 + 9). Plan's "N + 83" is stale after review fix 6ff6a0e added 19 cases |
| 12 | Hostile bodies bounded | VERIFIED | MAX_BODY :25; `-k stress` 9; full suite runs in 0.99 s |
| 13 | Log injection through file names | VERIFIED | _CONTROL :79, used :132; `-k inject` 1 |
| 14 | Edge concurrency: stale run cancelled; script leaves no state | PRESENT_BEHAVIOR_UNVERIFIED | No-state half proven by test_e2e_ui_pr_without_media_fails (git status empty). Cancel-on-edit half is only a text-shape test; needs a live GitHub run |
| 15 | A-WEB assumption recorded | VERIFIED (assumption to confirm) | UI_PATH_GLOBS :18-19; SUMMARY key-decisions; no web module exists yet |
| 16 | Goal: PRC-001 scenario (UI PR description shows media, non-UI PR not required) | VERIFIED | Truths 1-5 together |

**Score:** 15/16 truths verified (1 present, behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `.github/scripts/check_pr_media.py` | single path list, detection, CLI | VERIFIED | 170 lines, stdlib only, called by the workflow |
| `.github/workflows/pr-media.yml` | runs script on PR events | VERIFIED | 24 lines, wired to the script path |
| `.github/pull_request_template.md` | Screenshots / video section | VERIFIED | 6 lines |
| `CLAUDE.md` | one PRC-001 rule | VERIFIED | line 15 |
| `tests/test_pr_media_check.py` | logic + e2e tests | VERIFIED | 93 tests; no skip/xfail found |
| `tests/test_pr_media_workflow.py` | shape tests | VERIFIED | 9 tests |

`gsd-tools query verify.artifacts 16-01-PLAN.md`: exit 0, `all_passed: true`, 6/6.

### Key Link Verification

`gsd-tools query verify.key-links 16-01-PLAN.md`: exit 0, `all_verified: true`, 4/4.

| From | To | Via | Status |
|------|----|-----|--------|
| pr-media.yml | check_pr_media.py | the only run line (pr-media.yml:24) | WIRED |
| tests/test_pr_media_check.py | check_pr_media.py | spec_from_file_location + subprocess e2e | WIRED |
| tests/test_pr_media_workflow.py | pull_request_template.md | unedited template fed to check() | WIRED |
| CLAUDE.md | pr-media.yml | rule names the workflow file | WIRED |

### Prohibitions (plan must_haves.prohibitions)

| # | Prohibition | Tier | Disposition | Evidence |
|---|-------------|------|-------------|----------|
| 1 | Single UI path list; no workflow filter | test | ENFORCED | test_workflow_does_not_repeat_the_ui_path_list; test_workflow_runs_the_check_script_safely (no paths/branches keys). `git ls-files` outside .planning: only check_pr_media.py holds the globs. Note: CLAUDE.md:15 names the same categories in prose ("HTML, CSS, JS, templates, static files or the module that serves them"). Nothing matches against it, so it is not a second list; the owner may want it kept in sync |
| 2 | No file outside the six planned files | test | FLAGGED (holds, no wired test) | `git diff --stat main...HEAD -- .github/workflows/ci.yml openspec src data pyproject.toml uv.lock` is empty |
| 3 | No extras beyond the three owner pieces | judgment | FLAGGED (advisory verdict: holds) | one job, one step, stdlib imports only, no network |
| 4 | Fail closed | test | ENFORCED | test_main_rejects_non_pull_request_event (exit 2), `-k non_sha` 5 tests, test_workflow_runs_the_check_script_safely (no continue-on-error, no if:, no `\|\|`). Git error path: `check=True` at check_pr_media.py:149, code-proven, no dedicated test |
| 5 | No existing test edited or weakened | test | FLAGGED (holds, no wired test) | `git diff --name-status main...HEAD -- tests` shows only two `A` lines |
| 6 | No restating PRC-001 text | judgment | FLAGGED (advisory verdict: holds with a note) | see frontmatter human item; template paraphrases the spec without an ID |

### Behavioral Spot-Checks

Script run as a subprocess in a fresh tmp git repo with a pull_request event file (same entry the workflow uses):

| Behavior | Result | Status |
|----------|--------|--------|
| templates/search.html, null body | rc=1, PRC-001 message | PASS |
| static/app.css, drag-drop user-attachments URL | rc=0 `pr-media: ok` | PASS |
| web.py, relative committed image link | rc=0 | PASS |
| app/x.js, blob URL `?raw=true` | rc=0 | PASS |
| index.html, `<video src=...mp4>` | rc=0 | PASS |
| index.html, unedited template body | rc=1 | PASS |
| cli.py + README2.md, null body | rc=0 | PASS |
| search.py + tests file, null body | rc=0 | PASS |
| index.html, image only inside code fence | rc=1 | PASS |

### Probe Execution

No probe scripts declared or present. Not applicable.

### Requirements Coverage

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| PRC-001 UI pull requests show the change | 16-01 | SATISFIED (live CI run human) | Both halves of the requirement are enforced by the check; the template and the agent rule support it. No orphaned requirement maps to phase 16 |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | No TBD/FIXME/XXX/TODO in the six files | - | - |
| .github/workflows/pr-media.yml | 24 | Unpinned runner Python; script needs 3.11+ | Info | Works on ubuntu-latest (3.12) today |

### Human Verification Required

1. **Live GitHub run.** Open the phase 16 PR and a throwaway UI PR without media. Expected: phase 16 PR passes; the UI PR fails with PRC-001 and then passes after a description edit, without a new push. Why human: GitHub Actions behavior.
2. **Harness-opened PR.** Check that the check runs on a PR the harness opens. Expected: it runs (the harness must use a user token, not GITHUB_TOKEN). Why human: harness auth is outside the repo.
3. **Owner confirms A-DEL** (deleted or renamed UI file counts as UI).
4. **Owner confirms A-WEB** (web module is src/mnv/web.py or src/mnv/web/; API routes in it count as UI). The later web phase must keep these globs in sync.
5. **Branch protection.** Owner makes `PR media / media` a required check if a red check should block merge.
6. **Flagged prohibitions.** Two judgment-tier items (advisory verdicts) and two test-tier items without a wired test (git diff evidence holds). See the Prohibitions table.

### Gaps Summary

No gaps. Every ticket 25 item has code and test evidence, and tests and lint pass.
The status is human_needed because the re-run-on-edit behavior can only be seen on
GitHub, two design assumptions wait for the owner, and four prohibitions are flagged
for human review by rule.

---

_Verified: 2026-12-06T04:55:15Z_
_Verifier: Claude (gsd-verifier)_
