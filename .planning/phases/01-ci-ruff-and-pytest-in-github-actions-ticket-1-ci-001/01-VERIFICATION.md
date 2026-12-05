---
phase: 01-ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001
verified: 2026-12-05T18:41:54Z
status: human_needed
score: 9/10 must-haves verified
covered_files:
  - .github/workflows/ci.yml
  - .planning/phases/01-ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001/01-01-PLAN.md
  - .planning/phases/01-ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001/01-01-SUMMARY.md
  - tests/test_ci_workflow.py
covered_digest: "v4:sha256:ac42febe49156b633407e9ae4020c02f9e1de609b8c032a7fbeb899271b1b95f"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "A. After the engine opens the pull request for this phase, run `gh pr checks PR_NUMBER` (ticket checks 2 and 5)."
    expected: "A row for job `check` of workflow `CI` is listed with status pass."
    why_human: "Workers may not push or open pull requests, so only a real run on GitHub can show that the PR trigger fires and the run goes green. This run also covers what local checks cannot: the two pinned action SHAs resolve on GitHub, and the suite passes on Python 3.11 (local runs used 3.12.16)."
  - test: "B. After the PR is merged, run `gh run list --workflow ci.yml --branch main --event push --limit 1` (ticket check 1)."
    expected: "One run for the merge commit on main, with conclusion success."
    why_human: "Only a real push to main can start the push run."
  - test: "C. Open a throwaway PR (never merged) that adds a test asserting 1 == 2, then run `gh pr checks PR_NUMBER`. Close the PR and delete its branch afterwards (ticket check 4; the CI-001 scenario). The local equivalent already passed in Task 1."
    expected: "Job `check` of workflow `CI` has status fail, and its log shows the Pytest step failed."
    why_human: "Needs a pushed PR, and workers may not push. Verifier note: a literal `assert 1 == 2` also trips Ruff rule PLR0133 under the locked ruff 0.17.6, so both the Ruff and Pytest steps go red. Use `expected = 2; assert 1 == expected` to see a Pytest-only failure."
  - test: "D. Open a throwaway PR (never merged) that adds an unused import to a file under src/mnv, then run `gh pr checks PR_NUMBER`. Close the PR and delete its branch afterwards (ticket check 3). The local equivalent already passed in Task 2."
    expected: "Job `check` of workflow `CI` has status fail, and its log shows the Ruff step failed with F401."
    why_human: "Needs a pushed PR, and workers may not push."
  - test: "E. unverified, held-out test recommended. Backstop truth (concurrency): confirm that two quick pushes to one PR give two independent runs, and that a timed-out or cancelled run never ends as success."
    expected: "Each commit gets its own run and status. A cancelled or timed-out run shows cancelled or failure."
    reason: insufficient_spec
    why_human: "Backstop (non-inferable) truth: insufficient_spec. Only the absence of a `concurrency:` key was observed. Presence checks never qualify for a backstop truth, and no test exercises run concurrency."
  - test: "F. unverified-prohibition, human review recommended: 'MUST NOT change the repository from CI (no auto-fix, no formatter rewrite, no commit or push, no lock-file rewrite)'."
    expected: "Accept partial enforcement, or add a test that allows only the three known `run:` lines."
    why_human: "The current file complies (no fix, format or git step; `uv sync --locked` cannot rewrite the lock). Enforcement is partial. Mutation `contents: write` turns a test red, and `persist-credentials: false` is asserted, so a push would fail. But an extra `uv run ruff check --fix .` step before Ruff, or a `git commit` step, leaves all 7 tests green. An auto-fix step would also hide fixable ruff errors from ticket check 3."
  - test: "G. unverified-prohibition, human review recommended: 'MUST NOT check anything other than uv run ruff check . and uv run pytest (no extra lint, formatter check, coverage gate or Python matrix)'."
    expected: "Accept as reviewed by hand, or add enforcement."
    why_human: "The current file complies. No test enforces it: an extra `uv run ruff format --check .` step and a `strategy.matrix` with two Python versions each leave all 7 tests green."
  - test: "H. unverified-prohibition, human review recommended: 'MUST NOT send repository content to any third-party service; only actions/checkout and astral-sh/setup-uv are used'."
    expected: "Accept action-level enforcement, or also restrict `run:` lines."
    why_human: "The current file complies. Action-level enforcement works: adding a third `uses:` turns `test_only_pinned_first_party_actions` red. Run-level is not enforced: a `run: curl -T data/x https://...` step leaves all 7 tests green."
---

# Phase 1: CI: ruff and pytest in GitHub Actions (ticket 1, CI-001) Verification Report

**Phase Goal:** CI-001 (Lint and tests on every push and pull request) holds in GitHub Actions. The requirement text is in `openspec/changes/add-search-core/specs/ci/spec.md` lines 3-8 and is not restated here.
**Verified:** 2026-12-05T18:41:54Z
**Status:** human_needed
**Re-verification:** No. This is the initial verification.

## Verdict in short

All five ticket checks are proven as far as local evidence allows. No gaps were found. The result is: complete with 1 unverified non-inferable check and 3 flagged prohibitions.

The status is `human_needed` for two reasons:

- One backstop truth (concurrency) cannot be inferred from the file (item E, `reason: insufficient_spec`).
- All three test-tier prohibitions are enforced only in part (items F-H). The current file complies with each of them.

This is a CI (infrastructure) phase. Under the infrastructure scoping rule, the live GitHub checks A-D alone would not force `human_needed`. They are kept in the list because the plan's `<human-check>` blocks defer them, and they are the only way to see the workflow run on GitHub.

## Ticket acceptance criteria

| # | Criterion | Verdict | Evidence |
|---|-----------|---------|----------|
| 1 | Starts on every push to main | MET (config, local) | `ci.yml:3-5` `on:` / `push:` / `branches: [main]`. No other push filter keys. `test_triggers_push_main_and_pull_request` passes. The mutation `branches: [main, dev]` turns it red. actionlint 1.7.12 exits 0. GitHub fires `push` with a `branches` filter on every push whose ref matches (documented semantics). Live confirmation: check B. |
| 2 | Starts on every PR | MET (config, local) | `ci.yml:6` is a bare `pull_request:` with no `branches`, `paths` or `types` filter. GitHub's defaults are types opened, synchronize and reopened, for any base branch. The test asserts the block is empty. The mutation `paths: ["src/**"]` turns it red. Live confirmation: check A. |
| 3 | Fails if ruff reports an error | MET (local plus documented semantics) | `ci.yml:25-26` `- name: Ruff` / `run: uv run ruff check .`. It has no `if:` and no `continue-on-error`. A throwaway copy with `import os` in `src/mnv/__init__.py` gives `F401 'os' imported but unused`, `Found 1 error.`, and `ruff exit=1`. A non-zero step exit marks the step and the job failed. The mutation `continue-on-error: true` on Ruff turns `test_failures_are_not_swallowed` red. Live confirmation: check D. |
| 4 | Fails if pytest reports a failure | MET (local plus documented semantics) | `ci.yml:27-29` `- name: Pytest` / `if: ${{ !cancelled() && steps.sync.outcome == 'success' }}` / `run: uv run pytest`. A throwaway copy with a failing test gives `1 failed, 8 passed` and `pytest exit=1`. `!cancelled()` lets Pytest run after Ruff has failed. It does not change the job result. Any failed step fails the job. Removing the `if:` turns 2 tests red. Live confirmation: check C. |
| 5 | Passes when both pass | MET locally (Python 3.12.16, not 3.11) | In the repo: `uv sync --locked` exits 0. `uv run ruff check .` prints `All checks passed!` and exits 0. `uv run pytest` gives `8 passed` and exits 0. actionlint exits 0. Checkout and setup-uv are pinned by full SHA. Research checked them through the GitHub API in an earlier session. This session could not check them on GitHub. Live confirmation: check A, which also covers Python 3.11 and SHA resolution. |

**Local step-outcome matrix (scratch copies under `/private/tmp/claude-501/s/777403855596/scratchpad/ci-verify/`).** The workflow's commands were run in each copy, with the step gating rules applied by hand. `sim.sh` is the verifier's own model of those rules, not GitHub. The evidence is the command exit codes and the step conditions parsed from `ci.yml`.

| Copy | sync | ruff | pytest | job (by GitHub semantics) |
|------|------|------|--------|---------------------------|
| base (HEAD) | 0 | 0 | 0 | success |
| unused import | 0 | 1 (F401) | 0, still runs (`!cancelled()`) | failure |
| failing test (lint-clean) | 0 | 0 | 1 (`1 failed`) | failure |
| both injected | 0 | 1 | 1 | failure |

## Goal Achievement

### Observable Truths

| # | Truth (from 01-01-PLAN must_haves) | Status | Evidence |
|---|------------------------------------|--------|----------|
| 1 | Ticket check 1: push trigger is `branches: [main]` only | ✓ VERIFIED | See criterion 1 |
| 2 | Ticket check 2: bare `pull_request`, and only two triggers | ✓ VERIFIED | See criterion 2. The test asserts the keys are exactly `["push", "pull_request"]`. |
| 3 | Ticket check 3: Ruff runs exactly `uv run ruff check .`, and failure is not tolerated | ✓ VERIFIED | See criterion 3. The plan wording "no step carries an `if:`" is stale since fix commit 17744ef. The only `if:` is the Pytest one. `test_failures_are_not_swallowed` pins it as the only allowed condition. It does not tolerate failure. |
| 4 | Ticket check 4: Pytest runs exactly `uv run pytest`, and failure is not tolerated | ✓ VERIFIED | See criterion 4. The same stale `if:` wording applies, as in truth 3. |
| 5 | Ticket check 5: sync, ruff and pytest exit 0, and actionlint is clean | ✓ VERIFIED | See criterion 5 |
| 6 | SUMMARY has a "## CI-001 comparison" with evidence per clause | ✓ VERIFIED | `01-01-SUMMARY.md` has the heading and rows for spec lines 4 and 6-8. Warning: its text "no `if:`" for `ci.yml` lines 24-27 is stale after 17744ef. |
| 7 | Edge (empty): docs-only changes still start the run | ✓ VERIFIED | No `paths`/`paths-ignore` filter. The test rejects them, and the PR-paths mutation turns it red. |
| 8 | Edge (ordering): checkout, setup-uv, sync, Ruff, Pytest | ✓ VERIFIED | `ci.yml:16-29`. `test_steps_run_in_order` passes. |
| 9 | Edge (adjacency): one run per PR push, and separate named steps | ✓ VERIFIED | Push is limited to main (`ci.yml:5`). Steps `Ruff` and `Pytest` are separate (`ci.yml:25,27`). |
| 10 | Edge (concurrency, `verification: backstop`) | ⚠️ insufficient_spec | No `concurrency:` key is present, but presence does not qualify for a backstop truth. See human item E. |

**Score:** 9/10 truths verified (0 present-but-behavior-unverified; 1 backstop abstention)

The ROADMAP phase has no `success_criteria` list (`roadmap.get-phase 1`). The contract is the goal plus the ticket checks above.

### Prohibitions (all `verification: test`; fail closed)

| Prohibition | Current file | Wired enforcement (mutation result) | Disposition |
|-------------|--------------|-------------------------------------|-------------|
| No repo change from CI | complies | partial: `contents: write` turns a test red; `--fix` step stays green; `git commit && git push` step stays green | flagged (item F) |
| No extra checks | complies | none: `ruff format --check` step stays green; Python matrix stays green | flagged (item G) |
| No third-party upload | complies | partial: a third `uses:` turns a test red; a `curl` upload step stays green | flagged (item H) |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `.github/workflows/ci.yml` | Workflow CI, job check, 5 steps | ✓ VERIFIED | 29 lines. `verify.artifacts` all_passed. YAML parses with Ruby Psych (Psych prints `on` as `true`, a YAML 1.1 quirk; GitHub reads it as `on`). actionlint is clean. |
| `tests/test_ci_workflow.py` | 7 standard-library shape tests | ✓ VERIFIED | 134 lines, 7 tests, all pass. Run by `uv run pytest` through `testpaths = ["tests"]`. |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| tests/test_ci_workflow.py | .github/workflows/ci.yml | `WORKFLOW` path constant (line 10) | WIRED |
| ci.yml | uv.lock | `uv sync --locked` (`ci.yml:24`); uv.lock is tracked by git | WIRED |
| ci.yml | pyproject.toml | `uv run pytest` / `ruff check .` read `testpaths` and `line-length`; Python 3.11 meets `requires-python >=3.11` | WIRED |

### Data-Flow Trace (Level 4)

Not applicable. The phase renders no dynamic data.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Lock is current | `uv sync --locked` | exit 0 | ✓ PASS |
| Lint is clean | `uv run ruff check .` | `All checks passed!`, exit 0 | ✓ PASS |
| Tests pass | `uv run pytest` | `8 passed`, exit 0 | ✓ PASS |
| Workflow is valid | `actionlint .github/workflows/ci.yml` | no output, exit 0 | ✓ PASS |
| Ruff error makes lint fail | scratch copy, `uv run ruff check .` | F401, exit 1 | ✓ PASS |
| Failing test makes pytest fail | scratch copy, `uv run pytest` | `1 failed, 8 passed`, exit 1 | ✓ PASS |
| Live GitHub runs | n/a (no push allowed) | not run | ? SKIP, see items A-D |

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_ci_workflow.py | CI-001 | 7 | 0 | no (reads ci.yml only, writes nothing) | Value (exact text of triggers, steps, conditions) | Sufficient for workflow shape. Runtime job outcome is not exercised by any test; it rests on the exit-code demos and GitHub's documented semantics. |

Mutations observed with `pytest -rf`: `branches: [main, dev]` and PR `paths:` fail `test_triggers_push_main_and_pull_request`; `continue-on-error: true` fails `test_failures_are_not_swallowed`; a third `uses:` fails `test_only_pinned_first_party_actions`; `contents: write` fails `test_token_is_read_only`; removing the Pytest `if:` fails `test_pytest_step_runs_pytest` and `test_failures_are_not_swallowed`.

**Disabled tests on requirements:** 0. **Circular patterns detected:** 0. **Insufficient assertions:** 0.

Decision coverage gate: skipped, because the phase has no CONTEXT.md.

### Probe Execution

Not applicable. There are no `scripts/*/tests/probe-*.sh` files, and the plan declares no probes.

### Requirements Coverage

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| CI-001 (`openspec/changes/add-search-core/specs/ci/spec.md` lines 3-8) | 01-01-PLAN | ✓ SATISFIED locally; live confirmation pending (A-D) | Criteria 1-5 above. The spec scenario (lines 6-8) matches criterion 4. |

No orphaned requirements: REQUIREMENTS.md maps only CI-001 to this phase.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| ci.yml, test_ci_workflow.py | none | No TBD/FIXME/XXX/TODO/HACK | none | none |
| 01-01-SUMMARY.md | CI-001 comparison row 1 | Stale claim "no `if:`" after 17744ef | ⚠️ Warning | Documentation only. The code is correct. |
| 01-01-SUMMARY.md / PLAN | live check C | `assert 1 == 2` also trips Ruff PLR0133 | ℹ️ Info | The live red run would show two failed steps, not only Pytest. |

### Human Verification Required

Items A-D come from the plan's `<human-check>` blocks, with the expected text carried through unchanged. They are deferred live checks against an external service (GitHub). Items E-H come from this verification and are what drive `human_needed`. The full text is in the frontmatter.

1. **A: PR run is green.** `gh pr checks PR_NUMBER` should show job `check` passing. This also proves that the SHAs resolve and that Python 3.11 works.
2. **B: Push to main starts a run.** `gh run list --workflow ci.yml --branch main --event push --limit 1` should show success.
3. **C: Throwaway PR with a failing test.** Job `check` should fail, with Pytest failed.
4. **D: Throwaway PR with an unused import.** Job `check` should fail, with Ruff failed (F401).
5. **E: Concurrency backstop (unverified, held-out test recommended; `reason: insufficient_spec`).** Runs should be independent, and a cancelled run should never be green.
6. **F-H: Three prohibitions with partial or no test enforcement.** Accept them, or ask for a follow-up ticket for an allow-list test of `run:` lines.

### Gaps Summary

There are no blocking gaps. Every ticket check is backed by:

- the file's configuration (actionlint-valid);
- shape tests that turn red under targeted mutations;
- observed exit codes for the clean, ruff-broken and test-broken cases.

GitHub's documented step and job rules connect those exit codes to the job result. A non-zero step exit fails the job, and `!cancelled()` runs Pytest after a Ruff failure without changing that result.

What only a live run can show:

- the triggers actually fire;
- the pinned SHAs resolve;
- Python 3.11 on ubuntu-latest passes.

These are routed to checks A-D. They are not treated as gaps.

---

_Verified: 2026-12-05T18:41:54Z_
_Verifier: Claude (gsd-verifier)_
