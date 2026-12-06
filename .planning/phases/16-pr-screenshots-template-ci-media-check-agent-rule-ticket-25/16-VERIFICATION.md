---
phase: 16-pr-screenshots-template-ci-media-check-agent-rule-ticket-25
verified: 2026-12-06T06:00:35Z
status: passed
score: 16/16 must-haves verified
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
behavior_unverified: 0
overrides_applied: 1 # truth 14 counts toward the score; the other 6 entries close prior human items and one judgment prohibition
overrides:
  - must_have: "Edge concurrency (probe, resolved explicit): the concurrency group pr-media-<PR number> with cancel-in-progress: true cancels the older run when the description is edited again; the script writes no file and changes no git state"
    reason: "Owner decision, ticket 25 comment 10, answer 1: 'Live GitHub run: accepted on the tests; the next UI PR will show it live.' The no-state half is proven by test_e2e_ui_pr_without_media_fails; the trigger types and concurrency block are pinned by test_workflow_cancels_stale_runs_of_the_same_pr. Comment text relayed verbatim in the re-verification request"
    accepted_by: "SashaMarchuk (repo owner, write access); source: ticket 25 comment 10"
    accepted_at: "2026-12-06T06:00:35Z" # recording time; the comment's own timestamp was not provided
  - must_have: "Live GitHub run: the PR media check runs on GitHub on opened and edited events, fails a UI PR without media and passes after a description edit without a new push"
    reason: "Owner decision, ticket 25 comment 10, answer 1: accepted on the tests; the next UI PR shows it live. The owner also reviewed the workflow (pull_request not pull_request_target, contents: read, pinned checkout, no PR text in shell, SHAs validated) and approved it for .github/**"
    accepted_by: "SashaMarchuk (repo owner, write access); source: ticket 25 comment 10"
    accepted_at: "2026-12-06T06:00:35Z" # recording time
  - must_have: "Harness-opened PR: the PR media check runs on a PR the harness opens (user token, not GITHUB_TOKEN)"
    reason: "Owner decision, ticket 25 comment 10, answer 2: harness PRs here are opened with the owner's own gh user token, so workflows run. No change"
    accepted_by: "SashaMarchuk (repo owner, write access); source: ticket 25 comment 10"
    accepted_at: "2026-12-06T06:00:35Z" # recording time
  - must_have: "Owner confirms assumption A-DEL: a deleted or renamed UI file makes the PR a UI PR"
    reason: "Owner decision, ticket 25 comment 10, answer 3: yes, deleted or renamed UI files count as UI changes"
    accepted_by: "SashaMarchuk (repo owner, write access); source: ticket 25 comment 10"
    accepted_at: "2026-12-06T06:00:35Z" # recording time
  - must_have: "Owner confirms assumption A-WEB: the page-serving module is src/mnv/web.py or src/mnv/web/, and an API route in that module counts as UI"
    reason: "Owner decision, ticket 25 comment 10, answer 4: src/mnv/web.py / src/mnv/web/ is the right page module; keep the list as is. Ticket 22 currently renders its page inside api.py; the owner moves pages into web.py in a separate ticket, not here"
    accepted_by: "SashaMarchuk (repo owner, write access); source: ticket 25 comment 10"
    accepted_at: "2026-12-06T06:00:35Z" # recording time
  - must_have: "Owner makes 'PR media / media' a required check in branch protection"
    reason: "Owner decision, ticket 25 comment 10, answer 5: not a required check for now; the owner decides branch protection later. Out of scope for ticket 25, which asks only that the check fails"
    accepted_by: "SashaMarchuk (repo owner, write access); source: ticket 25 comment 10"
    accepted_at: "2026-12-06T06:00:35Z" # recording time
  - must_have: "MUST NOT restate PRC-001 requirement text: CLAUDE.md, the template and the failure message cite the ID PRC-001, copy no SHALL sentence and link no openspec/changes path; openspec/ is never edited"
    reason: "Owner decision, ticket 25 comment 10, answer 6: the template's short instruction is fine as it is; it links nothing new and adds no requirement. Evidence also holds: openspec/ has no diff, no SHALL sentence is copied, no openspec/changes path is linked"
    accepted_by: "SashaMarchuk (repo owner, write access); source: ticket 25 comment 10"
    accepted_at: "2026-12-06T06:00:35Z" # recording time
re_verification:
  previous_status: human_needed
  previous_score: 15/16
  gaps_closed:
    - "Truth 14 Edge concurrency (PRESENT_BEHAVIOR_UNVERIFIED) closed by owner override, answer 1"
    - "Human item: live GitHub run, closed by owner override, answer 1"
    - "Human item: harness-opened PR, closed by owner override, answer 2"
    - "Human item: A-DEL, closed by owner override, answer 3"
    - "Human item: A-WEB, closed by owner override, answer 4"
    - "Human item: branch protection, closed by owner override, answer 5"
    - "Judgment prohibition 'MUST NOT restate PRC-001 requirement text', closed by owner override, answer 6"
    - "Judgment prohibition 'MUST NOT go beyond the three owner pieces', closed by direct evidence per sub-clause (no override)"
    - "Test-tier prohibitions 'MUST NOT change any file outside the six planned files' and 'MUST NOT edit or weaken any existing test', closed by direct git diff evidence (no override)"
  gaps_remaining: []
  regressions: []
coincidental_reliance_items:
  - truth: "The script runs in CI as written (truth 8, workflow shape)"
    reason: undeclared-precondition
    harden: "The workflow uses the runner's unpinned python3; the script's possessive regex quantifiers need Python 3.11+ (ubuntu-latest ships 3.12). Owner decision, ticket 25 comment 10: 'Python version pin: not needed now.' Advisory only; pin a version if the runner image ever drifts"
---

# Phase 16: PR screenshots (template, CI media check, agent rule) Verification Report

**Phase Goal:** UI pull requests in this repo show the change (PRC-001): a PR template with a "Screenshots / video" section, a CI check that fails a UI PR (by changed path) whose description has no image or video, and one CLAUDE.md rule for agents.
**Verified:** 2026-12-06T06:00:35Z
**Status:** passed
**Re-verification:** Yes. The previous run was human_needed at 15/16. The repo owner then answered every human item in ticket 25, comment 10.

ROADMAP phase 16 has no success_criteria array. The contract is the goal, PRC-001
(openspec/changes/add-web-ui/specs/contributing/spec.md, read in full), the
owner-confirmed brief criteria below and the 15 plan truths. The code under
review has not changed since the previous verification. The fingerprint digest
is identical (`v4:sha256:b966c99d...`). Every check below was re-run in this
session anyway.

## Owner decisions applied (ticket 25, comment 10)

Comment author: SashaMarchuk (repo owner, write access). The text was relayed verbatim in the re-verification request.

| Owner answer | Prior item closed | Recorded as |
|--------------|-------------------|-------------|
| 1. Live GitHub run accepted on the tests | Live run human item; truth 14 (Edge concurrency, PRESENT_BEHAVIOR_UNVERIFIED); 16-VALIDATION.md manual row "check runs on GitHub on edited"; SUMMARY assumptions A1 (runner python3 3.11+), A6 (GitHub picks up the template) and A13 (base and head SHAs exist after fetch-depth: 0), which only a live PR proves | override x2 |
| 2. Harness PRs use the owner's gh user token | Harness-opened PR human item | override |
| 3. Deleted or renamed UI files count | A-DEL human item | override |
| 4. src/mnv/web.py / src/mnv/web/ is right; keep the list | A-WEB human item | override |
| 5. Not a required check for now; out of scope | Branch protection human item; 16-VALIDATION.md manual row "make the check required" | override |
| 6. Template instruction is fine as it is | Judgment prohibition "MUST NOT restate PRC-001 requirement text" | override |
| Python version pin: not needed now | coincidental_reliance advisory (already non-blocking) | note on the advisory |
| Workflow security review approved for .github/** | Brief: "workflow security review" check | evidence of owner review |

16-01-PLAN.md has no deferred `<human-check>` block (grep rc=1), and the two 16-VALIDATION.md manual-only rows both map to answers 1 and 5. The owner did not address the other three flagged prohibitions. They are closed by direct evidence below, not by override.

## Brief acceptance criteria (owner-confirmed)

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | The PR template contains a "Screenshots / video" section. | VERIFIED | .github/pull_request_template.md:4 `## Screenshots / video`. Placeholders sit only inside HTML comments (lines 5-6). `pytest tests/test_pr_media_workflow.py -k template`: 2 passed. Spot-check: unedited template body on an index.html PR gives rc=1 |
| 2 | The CI check fails on a PR that touches a UI path and has no image or video in its description. | VERIFIED | check_pr_media.py:121-138 and main() return 1 (line 166). Workflow pr-media.yml:24 runs it, with no continue-on-error, no if: and no `\|\|`. Spot-checks (scratch git repo, same entry as the workflow): templates/search.html with null body gives rc=1 and the PRC-001 message; a deleted static/app.css gives rc=1; a renamed templates/a.html gives rc=1; web.py with empty body gives rc=1; prose "see s.png" gives rc=1. `-k e2e`: 3 passed |
| 3 | The CI check passes on a UI PR whose description has an image or video, or a link to an image committed on the PR branch. | VERIFIED | Spot-checks: `![s](https://example.com/s.png)` gives rc=0; `<video src="https://github.com/user-attachments/assets/abc">` gives rc=0; a committed image via a markdown image `![search](docs/s.png)` gives rc=0; a plain link `[shot](docs/s.png)` gives rc=0; a blob URL `.../blob/branch/docs/s.png?raw=true` gives rc=0. `-k media_forms`: 17 passed |
| 4 | The CI check passes on a PR that touches no UI path, with no media required. | VERIFIED | Spot-checks: cli.py + README.md with null body gives rc=0 `pr-media: ok`; API-only search.py with null body gives rc=0. `-k no_ui`: 2 passed. test_e2e_no_ui_pr_passes_without_media passes |
| 5 | The UI path list lives in one place. | VERIFIED | UI_PATH_GLOBS at check_pr_media.py:15-23. `git grep` for the glob text outside .planning finds only check_pr_media.py:16-20. pr-media.yml has no paths/branches filter (grep rc=1). test_workflow_does_not_repeat_the_ui_path_list passes. Note: CLAUDE.md:15 names the same categories in prose ("HTML, CSS, JS, templates, static files or the module that serves them"). Nothing matches against that prose, so it is not a second list, but the owner may want it kept in sync |
| 6 | CLAUDE.md has the one agent rule. | VERIFIED | CLAUDE.md:15 is a single `- ` bullet under ## Rules citing PRC-001 and naming .github/workflows/pr-media.yml. `git diff main...HEAD -- CLAUDE.md`: +1/-0. `-k claude_md`: 1 passed |

Checks named in the brief:

| Check | Status | Evidence |
|-------|--------|----------|
| Automated tests for UI path classification (incl. deleted/renamed files, API-only/CLI-only negative case) | VERIFIED | `-k globs` 21 passed; `-k "rename or delete"` 2 passed; `-k no_ui` 2 passed (API-only src/mnv/search.py, CLI-only src/mnv/cli.py) |
| Automated tests for media detection | VERIFIED | `-k media_forms` 17, `-k non_media` 15, `-k comment_or_code` 17, `-k stress` 9: all passed |
| Workflow security review | VERIFIED (owner) | Owner reviewed and approved for .github/** in comment 10. Code agrees: `on: pull_request` only, `permissions: contents: read`, checkout pinned to 3d3c42e5..., `persist-credentials: false`, no `${{` in the run line, SHA regex at check_pr_media.py:143-145. `actionlint` clean |
| Live GitHub run accepted on tests alone | PASSED (override) | Owner answer 1 |

## Goal Achievement

### Observable Truths (plan must-haves)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | E2E tracer: UI PR null body exits 1, screenshot body prints `pr-media: ok`, CLI-only exits 0 | VERIFIED | `-k e2e` 3 passed; own spot-checks reproduce all three |
| 2 | Non-UI PRs pass with any body | VERIFIED | `-k no_ui` 2 passed; spot-checks cli_only, api_only rc=0 |
| 3 | One path list, 7 globs, case-insensitive, `**/` matches root, near misses rejected | VERIFIED | check_pr_media.py:15-46; `-k globs` 21 passed (plan said 19; +2 from review fix 6ff6a0e) |
| 4 | Media forms counted / non-media rejected | VERIFIED | `-k media_forms` 17, `-k non_media` 15 (grown from 13/8 by review fix) |
| 5 | Comments and code ignored; real image after them counts | VERIFIED | `-k comment_or_code` 17 passed; unedited template rc=1 |
| 6 | A-DEL: delete/rename counts as UI | VERIFIED | `--no-renames` at :147; `-k "rename or delete"` 2 passed; spot-checks rc=1. Assumption confirmed by owner (answer 3) |
| 7 | Fail closed: non-PR event exit 2, bad SHA ValueError, git error raises | VERIFIED | `-k non_pull_request` 1, `-k non_sha` 5; spot-check `{"pull_request":null}` gives rc=2; `check=True` at :149 |
| 8 | Workflow shape | VERIFIED (coincidental-reliance) | `-k test_workflow_` 6 passed; actionlint clean. Relies on the runner's python3 being 3.11+; the owner declined a pin for now |
| 9 | Template O2a | VERIFIED | `-k template` 2 passed |
| 10 | CLAUDE.md O2c | VERIFIED | `-k claude_md` 1 passed; diff +1/-0 |
| 11 | CI-001 untouched and suite green | VERIFIED | `git diff main...HEAD -- .github/workflows/ci.yml tests/test_ci_workflow.py` empty; `uv run pytest -q`: `260 passed in 1.25s`; `uv run ruff check .`: `All checks passed!`; `tests/test_ci_workflow.py` 7 passed. 260 = 158 base + 102 new (the plan's "N + 83" is stale after the review fix added 19 cases) |
| 12 | Hostile bodies bounded | VERIFIED | `-k stress` 9 passed in 0.15 s |
| 13 | Log injection through file names | VERIFIED | `-k inject` 1 passed |
| 14 | Edge concurrency: stale run cancelled; script leaves no state | PASSED (override) | Override: live run accepted on the tests, by SashaMarchuk, ticket 25 comment 10, answer 1. The no-state half is test-proven (test_e2e_ui_pr_without_media_fails asserts a clean `git status`). The cancel half is pinned by test_workflow_cancels_stale_runs_of_the_same_pr |
| 15 | A-WEB assumption recorded | VERIFIED | UI_PATH_GLOBS :18-19; recorded in the SUMMARY; owner confirmed (answer 4) |
| 16 | Goal: PRC-001 scenario (UI PR shows media; non-UI PR not required) | VERIFIED | Brief criteria 2-4 and truths 1-5 |

**Score:** 16/16 truths verified (15 VERIFIED, 1 PASSED (override); 0 present, behavior-unverified)

### Required Artifacts

`gsd-tools query verify.artifacts 16-01-PLAN.md`: exit 0, `all_passed: true`, 6/6.

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `.github/scripts/check_pr_media.py` | single path list, detection, CLI | VERIFIED | 170 lines, stdlib only (json, os, re, subprocess, sys, html.parser); called by the workflow |
| `.github/workflows/pr-media.yml` | runs script on PR events | VERIFIED | 24 lines; one job, two steps (checkout, run) as planned |
| `.github/pull_request_template.md` | Screenshots / video section | VERIFIED | 6 lines |
| `CLAUDE.md` | one PRC-001 rule | VERIFIED | line 15 |
| `tests/test_pr_media_check.py` | logic + e2e tests | VERIFIED | 93 tests; no skip/xfail (grep empty) |
| `tests/test_pr_media_workflow.py` | shape tests | VERIFIED | 9 tests |

### Key Link Verification

`gsd-tools query verify.key-links 16-01-PLAN.md`: exit 0, `all_verified: true`, 4/4.

| From | To | Via | Status |
|------|----|-----|--------|
| pr-media.yml | check_pr_media.py | the only run line (pr-media.yml:24) | WIRED |
| tests/test_pr_media_check.py | check_pr_media.py | spec_from_file_location + subprocess e2e | WIRED |
| tests/test_pr_media_workflow.py | pull_request_template.md | unedited template fed to check() | WIRED |
| CLAUDE.md | pr-media.yml | rule names the workflow file | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| check_pr_media.py main() | PR body, base/head SHA | `GITHUB_EVENT_PATH` event JSON (:157-159) | yes | FLOWING |
| check_pr_media.py main() | changed paths | `git diff --name-only --no-renames -z base...head` (:146-152) | yes | FLOWING |

### Prohibitions (plan must_haves.prohibitions)

| # | Prohibition | Tier | Disposition | Evidence |
|---|-------------|------|-------------|----------|
| 1 | Single UI path list; no workflow filter | test | ENFORCED (workflow) + direct evidence (rest of repo) | test_workflow_does_not_repeat_the_ui_path_list asserts no UI_PATH_GLOBS entry and no `*.html` in pr-media.yml; test_workflow_runs_the_check_script_safely asserts no paths/paths-ignore/branches/branches-ignore key. These tests cover only the workflow; for src/mnv, config and CLAUDE.md, `git grep` for the glob text outside .planning finds only check_pr_media.py. CLAUDE.md:15 names the categories in prose; nothing matches against it, so it is not a second list |
| 2 | No file outside the six planned files (.planning excepted) | test | VERIFIED (direct evidence) | `git diff --name-status main...HEAD` without .planning lists exactly six entries: A .github/pull_request_template.md, A .github/scripts/check_pr_media.py, A .github/workflows/pr-media.yml, M CLAUDE.md, A tests/test_pr_media_check.py, A tests/test_pr_media_workflow.py. `git diff --name-status main...HEAD -- .github/workflows/ci.yml openspec src data .harness pyproject.toml uv.lock` is empty, so no dependency was added. The previous fail-closed flag (no wired test) is closed on this deterministic diff, as the re-verification request directs |
| 3 | No extras beyond the three owner pieces | judgment | VERIFIED (direct evidence per sub-clause) | No PR comments, labels or bot posts: workflow permissions are only `contents: read`, and grep for `issues\|pull-requests\|write\|gh \|comment\|label` in pr-media.yml is empty (rc=1). No network or API call: the script imports only json, os, re, subprocess, sys, html.parser; grep for `urllib\|http.client\|requests\|socket\|api.github` is empty; its only subprocess is `git diff`. No linked-image-exists check: the only file access is `open(env["GITHUB_EVENT_PATH"])` (:157), with no `os.path`/`exists`/`Path`. No video-length check: no duration/length/ffprobe code. No extra job or step: one job (`media`) with two steps (pinned checkout, one run line), the planned shape. The owner also reviewed the workflow and approved .github/** |
| 4 | Fail closed | test | ENFORCED | `-k non_pull_request` (exit 2), `-k non_sha` 5, workflow test forbids continue-on-error / if: / `\|\|`; `check=True` at :149 |
| 5 | No existing test edited, deleted, skipped or weakened | test | VERIFIED (direct evidence) | `git diff --name-status main...HEAD -- tests` shows only `A tests/test_pr_media_check.py` and `A tests/test_pr_media_workflow.py`; no existing test file is modified. tests/test_ci_workflow.py passes unedited (7 passed). The new files contain no skip/xfail |
| 6 | No restating PRC-001 text | judgment | PASSED (override) | Owner answer 6. Evidence also holds: openspec/ has no diff; CLAUDE.md:15 and the failure message cite PRC-001, copy no SHALL sentence and link no openspec/changes path |

### Behavioral Spot-Checks

I ran the script as a subprocess in fresh scratch git repos, with a pull_request event file. This is the same entry the workflow uses.

| Behavior | Result | Status |
|----------|--------|--------|
| templates/search.html, null body | rc=1, PRC-001 message | PASS |
| templates/search.html, `![s](https://example.com/s.png)` | rc=0 `pr-media: ok` | PASS |
| templates/search.html + committed docs/s.png, `![search](docs/s.png)` | rc=0 | PASS |
| templates/search.html + committed docs/s.png, plain link `[shot](docs/s.png)` | rc=0 | PASS |
| templates/search.html, blob URL `?raw=true` | rc=0 | PASS |
| static/app.js, `<video src=...user-attachments/assets/abc>` | rc=0 | PASS |
| index.html, unedited template body | rc=1 | PASS |
| cli.py + README.md, null body | rc=0 | PASS |
| search.py (API-only), null body | rc=0 | PASS |
| delete static/app.css, null body | rc=1 | PASS |
| rename templates/a.html to old.txt, null body | rc=1 | PASS |
| web.py, empty body | rc=1 | PASS |
| templates/search.html, prose "see s.png" | rc=1 | PASS |
| `{"pull_request": null}` event | rc=2, `pr-media: not a pull_request event` | PASS |

### Probe Execution

No probe scripts are declared or present, so this step does not apply.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| PRC-001 | 16-01 | UI pull requests show the change (openspec/changes/add-web-ui/specs/contributing/spec.md) | SATISFIED | Both SHALL halves are enforced by the check (brief criteria 2-4). The template and the agent rule support it. The live run was accepted on tests by the owner. No orphaned requirement maps to phase 16 |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (six phase files) | - | No TBD/FIXME/XXX/TODO/HACK (grep rc=1) | - | - |
| .github/workflows/pr-media.yml | 24 | Unpinned runner Python; script needs 3.11+ | Info | Works on ubuntu-latest (3.12); owner declined a pin for now |
| .github/scripts/check_pr_media.py | 18-19 | Page module globs are web.py / web/ only | Info | Owner answer 4: ticket 22 renders its page inside api.py today. A page change in api.py is not detected until the owner moves pages into web.py in a separate ticket. Out of scope by owner decision |

### Human Verification Required

None. Every prior human item is closed by an owner decision (ticket 25, comment 10) or by direct evidence.

### Gaps Summary

No gaps. Every brief acceptance criterion and every plan truth has code and test
evidence. The full suite passes (260 passed). Ruff and actionlint are clean.
The previous human_needed status had three causes. The owner answered the
re-run-on-edit, harness-token, A-DEL, A-WEB, branch-protection and
template-wording items in ticket 25, comment 10. Those are recorded as
overrides. The two test-tier prohibitions and the "beyond the three owner
pieces" prohibition are now proven by direct git diff and grep evidence. One
advisory remains: the unpinned runner Python. It does not affect the status.

---

_Verified: 2026-12-06T06:00:35Z_
_Verifier: Claude (gsd-verifier)_
