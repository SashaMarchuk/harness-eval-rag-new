---
phase: 01-ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001
verified: 2026-12-05T20:18:27Z
status: human_needed
score: 9/10 must-haves verified
covered_files:
  - .github/workflows/ci.yml
  - .planning/phases/01-ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001/01-01-PLAN.md
  - .planning/phases/01-ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001/01-01-SUMMARY.md
  - tests/test_ci_workflow.py
covered_digest: "v4:sha256:ac42febe49156b633407e9ae4020c02f9e1de609b8c032a7fbeb899271b1b95f"
behavior_unverified: 0
overrides_applied: 0 # No override recorded. The lane t1 review comment does not accept any failed or flagged item by name; see "Override decision".
re_verification:
  previous_status: human_needed
  previous_score: 9/10
  gaps_closed: []
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "A. After the engine opens the pull request for this phase, run `gh pr checks PR_NUMBER` (ticket checks 2 and 5)."
    expected: "A row for job `check` of workflow `CI` is listed with status pass."
    why_human: "Workers may not push or open pull requests, so only a real run on GitHub can show that the PR trigger fires and the run goes green. This run also covers what local checks cannot: the two pinned action SHAs resolve on GitHub, and the suite passes on Python 3.11 (local runs used 3.12.16). Owner: the lane t1 reviewer wrote 'I will check the CI result on the PR and merge the `.github/**` change myself if it is green.' Status: pending until that PR run exists."
  - test: "B. After the PR is merged, run `gh run list --workflow ci.yml --branch main --event push --limit 1` (ticket check 1)."
    expected: "One run for the merge commit on main, with conclusion success."
    why_human: "Only a real push to main can start the push run. The review comment does not mention this check, so it has no owner yet."
  - test: "C. Open a throwaway PR (never merged) that adds a test asserting 1 == 2, then run `gh pr checks PR_NUMBER`. Close the PR and delete its branch afterwards (ticket check 4; the CI-001 scenario). The local equivalent already passed in Task 1."
    expected: "Job `check` of workflow `CI` has status fail, and its log shows the Pytest step failed."
    why_human: "Needs a pushed PR, and workers may not push. The review comment covers only the real PR, not a throwaway red PR. Verifier note: a literal `assert 1 == 2` also trips Ruff rule PLR0133 under the locked ruff, so both steps go red. Use `expected = 2; assert 1 == expected` to see a Pytest-only failure (this form was used in the local demo)."
  - test: "D. Open a throwaway PR (never merged) that adds an unused import to a file under src/mnv, then run `gh pr checks PR_NUMBER`. Close the PR and delete its branch afterwards (ticket check 3). The local equivalent already passed in Task 2."
    expected: "Job `check` of workflow `CI` has status fail, and its log shows the Ruff step failed with F401."
    why_human: "Needs a pushed PR, and workers may not push. The review comment does not mention a throwaway red PR."
  - test: "E. unverified, held-out test recommended. Backstop truth (concurrency): confirm that two quick pushes to one PR give two independent runs, and that a timed-out or cancelled run never ends as success. Or accept the stated GitHub default in writing."
    expected: "Each commit gets its own run and status. A cancelled or timed-out run shows cancelled or failure."
    reason: insufficient_spec
    why_human: "Backstop (non-inferable) truth: insufficient_spec. Only the absence of a `concurrency:` key was observed. Presence never qualifies for a backstop truth, and no test exercises run concurrency. The review comment does not mention concurrency."
  - test: "F. unverified-prohibition, human review recommended: 'MUST NOT change the repository from CI (no auto-fix, no formatter rewrite, no commit or push, no lock-file rewrite)'."
    expected: "A person with write access accepts, by name of this prohibition, that it is reviewed by hand and only partly enforced by tests."
    why_human: "The current file complies, and the reviewer confirmed the read-only token. Enforcement is partial (re-run this session): `contents: write` turns `test_token_is_read_only` red, but an extra `uv run ruff check --fix .` step or a `git commit -am x && git push` step leaves all 7 workflow tests green. The reviewer ruled out adding more shape tests, so the open question is only acceptance, not a new test."
  - test: "G. unverified-prohibition, human review recommended: 'MUST NOT check anything other than uv run ruff check . and uv run pytest (no extra lint, formatter check, coverage gate or Python matrix)'."
    expected: "A person with write access accepts, by name of this prohibition, that it is reviewed by hand with no test enforcement."
    why_human: "The current file complies (the reviewer named only 'ruff and pytest'). No test enforces it (re-run this session): an extra `uv run ruff format --check .` step and a two-version `strategy.matrix` each leave all 7 workflow tests green."
  - test: "H. unverified-prohibition, human review recommended: 'MUST NOT send repository content to any third-party service; only actions/checkout and astral-sh/setup-uv are used'."
    expected: "A person with write access accepts, by name of this prohibition, that action-level enforcement is enough and `run:` lines are reviewed by hand."
    why_human: "The current file complies. Action-level enforcement works: a third `uses:` turns `test_only_pinned_first_party_actions` red. Run-level is not enforced: a `run: curl -T data/x https://...` step leaves all 7 workflow tests green. The review comment does not mention third-party services."
audit_acknowledged:
  milestone: v2.0
  at: 2026-12-06
  status: human_needed
---

# Phase 1: CI: ruff and pytest in GitHub Actions (ticket 1, CI-001) Verification Report

**Phase Goal:** CI-001 (Lint and tests on every push and pull request) holds in GitHub Actions. The requirement text is in `openspec/changes/add-search-core/specs/ci/spec.md` lines 3-8 and is not restated here. The change has `proposal.md` (read) and no `design.md`.
**Verified:** 2026-12-05T20:18:27Z
**Status:** human_needed
**Re-verification:** Yes. The previous report (commit d5b1043, status human_needed, 9/10) had no gaps. This run re-checks every item and weighs one new input: the lane t1 human review comment.

## Verdict in short

All five ticket checks are met as far as local evidence can show. No gaps. No regressions.

The status stays `human_needed`. Two things drive it:

- Item E (concurrency backstop) still has no evidence. A backstop truth needs a test or an observed run, and the review comment does not mention it.
- Items F-H (three test-tier prohibitions) are still only partly enforced. The current file complies with all three, but no one has accepted them by name.

Items A-D (live GitHub runs) are still pending. The reviewer now owns check A on the real PR. B, C and D have no owner.

No product file changed since the last verification. `git diff --stat d5b1043 -- .github tests pyproject.toml uv.lock` is empty, and the fingerprint digest is the same as before.

## Override decision (new input: lane t1 review comment)

The comment, from a person with write access, says the workflow "matches CI-001: push to main + every PR, ruff and pytest, read-only token, pytest still runs after a ruff failure. Approved." It defers the live run to the PR and says the reviewer will check it and merge if green. It adds a note for later: keep the shape tests, but add no more of that kind.

**Overrides applied: 0.** Reasons, per item:

| Item | Override? | Reason |
|------|-----------|--------|
| A (PR run green) | No | A is a deferred live check, not a failed truth. Overrides do not suppress `human_needed` items. The comment defers A to the PR; it does not report a result. The item now has an owner (the reviewer). |
| B (push-to-main run) | No | The comment does not mention it. |
| C, D (throwaway red PRs) | No | The comment covers only the real PR. It does not waive the red-run checks. |
| E (concurrency backstop) | No | The comment does not mention concurrency. A backstop truth needs explicit evidence (a passing held-out test or an observed run). An approval of the file is presence evidence only. |
| F, G, H (prohibitions) | No | Flagged prohibitions need an explicit per-item human resolution. "Approved" covers the file matching CI-001, which was already shown. The shape-test note is marked "not for this ticket", so it is guidance, not an acceptance of partial enforcement. The comment also gives no name or date for `accepted_by` / `accepted_at`, and these would have to be made up. |

**What the review did settle.** These facts are now recorded with a human source:

- A person reviewed `ci.yml` by hand and found that it matches CI-001.
- The read-only token and "pytest still runs after a ruff failure" are human-confirmed. The second one is the reason for the Pytest `if:`. So the stale plan wording "no step carries an `if:`" (truths 3 and 4) is an approved deviation, not a defect.
- More text-coupled shape tests are ruled out as a fix for F-H. The only open action for F-H is a written acceptance.

**Sentence that would close E and F-H.** One reply from a person with write access, for example: "I accept F, G and H as reviewed by hand with partial test enforcement, and I accept GitHub's default run concurrency for E." With that reply, the next verification can record four overrides with that person and date.

## Ticket acceptance criteria

| # | Criterion | Verdict | Evidence (re-run this session unless marked) |
|---|-----------|---------|----------------------------------------------|
| 1 | Starts on every push to main | MET (config, local) | `ci.yml:3-5` `on:` / `push:` / `branches: [main]`, no other push filter. `test_triggers_push_main_and_pull_request` passes. actionlint 1.7.12 exits 0. Live confirmation: check B. |
| 2 | Starts on every PR | MET (config, local) | `ci.yml:6` is a bare `pull_request:` with no filter, so GitHub's defaults apply (opened, synchronize, reopened; any base branch). The test asserts the block is empty. Human review confirms "every PR". Live confirmation: check A. |
| 3 | Fails if ruff reports an error | MET (local plus documented semantics) | `ci.yml:25-26` Ruff runs `uv run ruff check .` with no `if:` and no `continue-on-error`. Scratch copy with `import os` added to `src/mnv/__init__.py`: `F401 'os' imported but unused`, `Found 1 error.`, ruff exit 1. A non-zero step exit fails the job. Mutation `continue-on-error: true` on Ruff turns `test_failures_are_not_swallowed` and `test_ruff_step_runs_ruff_check` red. Live confirmation: check D. |
| 4 | Fails if pytest reports a failure | MET (local plus documented semantics) | `ci.yml:27-29` Pytest runs `uv run pytest` with `if: ${{ !cancelled() && steps.sync.outcome == 'success' }}`. Scratch copy with a lint-clean failing test: ruff exit 0, `1 failed, 8 passed`, pytest exit 1. The condition lets Pytest run after a Ruff failure (human-confirmed intent). It does not change the job result: any failed step fails the job. Live confirmation: check C. |
| 5 | Passes when both pass | MET locally (Python 3.12.16, not 3.11) | In the repo: `uv sync --locked` exit 0; `uv run ruff check .` prints `All checks passed!`, exit 0; `uv run pytest` gives `8 passed`, exit 0; actionlint exit 0. Python 3.11 and SHA resolution on GitHub are not shown locally. Live confirmation: check A. |

**Local step outcomes** (scratch copies under `/private/tmp/claude-501/s/189676222963/scratchpad/ci-reverify/`, made from `git ls-files`, run with `--offline`):

| Copy | sync | ruff | pytest | job (by GitHub semantics) |
|------|------|------|--------|---------------------------|
| base (HEAD) | 0 | 0 | 0 (`8 passed`) | success |
| ruffbad (unused import) | 0 | 1 (F401, 1 error) | 0, still runs | failure |
| testbad (failing test) | 0 | 0 | 1 (`1 failed, 8 passed`) | failure |

## Goal Achievement

### Observable Truths

| # | Truth (from 01-01-PLAN must_haves) | Status | Evidence |
|---|------------------------------------|--------|----------|
| 1 | Ticket check 1: push trigger is `branches: [main]` only | ✓ VERIFIED | Criterion 1 |
| 2 | Ticket check 2: bare `pull_request`, and only two triggers | ✓ VERIFIED | Criterion 2. The test asserts the keys are exactly `["push", "pull_request"]`. |
| 3 | Ticket check 3: Ruff runs exactly `uv run ruff check .`, failure not tolerated | ✓ VERIFIED | Criterion 3. The plan wording "no step carries an `if:`" is stale since fix commit 17744ef (Pytest now has one `if:`). The reviewer approved that behaviour. `test_failures_are_not_swallowed` allows only that one condition. |
| 4 | Ticket check 4: Pytest runs exactly `uv run pytest`, failure not tolerated | ✓ VERIFIED | Criterion 4. Same stale `if:` wording as truth 3, same approval. |
| 5 | Ticket check 5: sync, ruff and pytest exit 0, actionlint clean | ✓ VERIFIED | Criterion 5 |
| 6 | SUMMARY has "## CI-001 comparison" with evidence per clause | ✓ VERIFIED | Heading and rows for spec lines 4 and 6-8 exist. Warning: its "no `if:`" text is stale after 17744ef. |
| 7 | Edge (empty): docs-only changes still start the run | ✓ VERIFIED | No `paths`/`paths-ignore` filter; the test rejects them. |
| 8 | Edge (ordering): checkout, setup-uv, sync, Ruff, Pytest | ✓ VERIFIED | `ci.yml:16-29`; `test_steps_run_in_order` passes. |
| 9 | Edge (adjacency): one run per PR push; separate named steps | ✓ VERIFIED | Push limited to main (`ci.yml:5`); `Ruff` and `Pytest` are separate steps. |
| 10 | Edge (concurrency, `verification: backstop`) | ⚠️ insufficient_spec | No `concurrency:` key, but presence does not qualify. No override (see Override decision). Human item E. |

**Score:** 9/10 truths verified (0 present-but-behavior-unverified; 1 backstop abstention; 0 overrides)

The ROADMAP phase has no `success_criteria` list (`roadmap.get-phase 1`). The contract is the goal plus the ticket checks. No later phase exists in the milestone, so nothing is deferred.

### Prohibitions (all `verification: test`; fail closed)

Mutation results below were re-run this session on scratch copies (`m-*` folders under the scratch path above).

| Prohibition | Current file | Wired enforcement (mutation result) | Disposition |
|-------------|--------------|-------------------------------------|-------------|
| No repo change from CI | complies; read-only token human-confirmed | partial: `contents: write` turns `test_token_is_read_only` red; `ruff check --fix` step and `git commit && git push` step stay green (7 passed) | flagged, item F |
| No extra checks | complies | none: `ruff format --check` step and a Python matrix stay green (7 passed) | flagged, item G |
| No third-party upload | complies | partial: a third `uses:` turns `test_only_pinned_first_party_actions` red; a `curl -T` upload step stays green (7 passed) | flagged, item H |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `.github/workflows/ci.yml` | Workflow CI, job check, 5 steps | ✓ VERIFIED | 29 lines, unchanged since d5b1043. actionlint clean. Human-reviewed and approved. |
| `tests/test_ci_workflow.py` | 7 standard-library shape tests | ✓ VERIFIED | 7 tests pass. Collected by `uv run pytest` through `testpaths = ["tests"]`. The reviewer asked to keep them. |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| tests/test_ci_workflow.py | .github/workflows/ci.yml | `WORKFLOW` path constant (line 10) | WIRED |
| ci.yml | uv.lock | `uv sync --locked` (`ci.yml:24`); exit 0 this session | WIRED |
| ci.yml | pyproject.toml | `uv run pytest` / `ruff check .` read `testpaths` and `line-length`; Python 3.11 meets `requires-python >=3.11` | WIRED |

### Data-Flow Trace (Level 4)

Not applicable. The phase renders no dynamic data.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Lock is current | `uv sync --locked` | exit 0 | ✓ PASS |
| Lint is clean | `uv run ruff check .` | `All checks passed!`, exit 0 | ✓ PASS |
| Tests pass | `uv run pytest` | `8 passed`, exit 0 | ✓ PASS |
| Workflow is valid | `actionlint .github/workflows/ci.yml` (1.7.12) | no output, exit 0 | ✓ PASS |
| Ruff error fails lint | scratch `ruffbad`, `uv run ruff check .` | F401, exit 1 | ✓ PASS |
| Failing test fails pytest | scratch `testbad`, `uv run pytest` | `1 failed, 8 passed`, exit 1 | ✓ PASS |
| Live GitHub runs | n/a (no push allowed) | not run | ? SKIP, items A-D |

### Probe Execution

Not applicable. There are no `scripts/*/tests/probe-*.sh` files, and the plan declares no probes.

### Requirements Coverage

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| CI-001 (`openspec/changes/add-search-core/specs/ci/spec.md` lines 3-8) | 01-01-PLAN | ✓ SATISFIED locally and by human review; live confirmation pending (A-D) | Criteria 1-5. The spec scenario (lines 6-8) matches criterion 4. |

No orphaned requirements: REQUIREMENTS.md maps only CI-001 to this phase.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| ci.yml, test_ci_workflow.py | none | No TBD/FIXME/XXX/TODO/HACK | none | none |
| 01-01-SUMMARY.md | CI-001 comparison row 1 | Stale claim "no `if:`" after 17744ef | ⚠️ Warning | Documentation only. The behaviour is correct and human-approved. |
| tests/test_ci_workflow.py | whole file | Tests coupled to YAML text | ℹ️ Info | The reviewer accepts them for now and asks for no more of this kind (a note for later tickets). |

### Human Verification Required

Items A-D come from the plan's `<human-check>` blocks, with the expected text unchanged. Items E-H come from verification and drive `human_needed`. Full text is in the frontmatter.

1. **A: PR run is green.** `gh pr checks PR_NUMBER` shows job `check` passing. Owner: the lane t1 reviewer, before merge. This also covers SHA resolution and Python 3.11.
2. **B: Push to main starts a run.** After merge, `gh run list --workflow ci.yml --branch main --event push --limit 1` shows success. No owner yet.
3. **C: Throwaway PR with a failing test.** Job `check` fails at Pytest. No owner yet.
4. **D: Throwaway PR with an unused import.** Job `check` fails at Ruff (F401). No owner yet.
5. **E: Concurrency backstop** (`reason: insufficient_spec`). Observe two quick pushes, or accept GitHub's default in writing.
6. **F-H: Three prohibitions with partial or no test enforcement.** Need a written acceptance by name. Adding more shape tests is ruled out by the reviewer.

### Gaps Summary

There are no blocking gaps. Every ticket check is backed by the workflow's configuration, shape tests that turn red under targeted mutations, the observed exit codes, and now a human review of the file. GitHub's documented step and job rules connect the exit codes to the job result.

The review comment does not close any open item. It defers the live run (A) to the PR and approves the file. It does not accept E, F, G or H by name. These stay open for a person.

---

_Verified: 2026-12-05T20:18:27Z_
_Verifier: Claude (gsd-verifier)_
