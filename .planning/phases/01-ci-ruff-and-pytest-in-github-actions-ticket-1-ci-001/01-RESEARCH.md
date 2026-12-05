# Phase 1: CI: ruff and pytest in GitHub Actions (ticket 1, CI-001) - Research

**Researched:** 2026-12-06
**Domain:** GitHub Actions workflow for a uv-managed Python project
**Confidence:** HIGH

## Project Constraints (from CLAUDE.md)

- Keep it small and deterministic: no API keys, no network calls, no embeddings (product code). CI needs no secrets.
- Every change comes with tests. Never skip or weaken a test.
- Do only what the ticket asks. Extra ideas go in a new ticket.
- PRs and code comments in English.
- Requirement text lives only in `openspec/`. GSD never edits `openspec/`. Do not restate or reword CI-001 elsewhere.
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .`.

<phase_requirements>
## Phase Requirements

Full text read from `openspec/changes/add-search-core/specs/ci/spec.md` (lines 3-8). Verbatim:

> ### Requirement: CI-001 Lint and tests on every push and pull request
> The repository SHALL run `ruff check` and `pytest` in GitHub Actions on every push to `main` and on every pull request, and the run SHALL fail when either command fails.
>
> #### Scenario: A pull request with a failing test
> - **WHEN** a pull request contains a test that fails
> - **THEN** the CI run for that pull request fails

| ID | Description | Research Support |
|----|-------------|------------------|
| CI-001 | Lint and tests on every push and pull request | Workflow shape and local proof below |
</phase_requirements>

No CONTEXT.md exists (unattended run). No `.claude/skills/` or `.agents/skills/` directory exists.

## Summary

This is a one-file change: `.github/workflows/ci.yml`, plus one pytest file that proves the workflow's shape locally. Nothing in the repo needs to change otherwise. No `.github/` directory exists today [VERIFIED: `ls -a` of the repo root this session]. Locally `uv sync --locked` succeeds (lock is current), `uv run ruff check .` prints "All checks passed!", and `uv run pytest -q` prints "1 passed" [VERIFIED: run this session; ruff 0.17.6, uv 0.13.8].

The workflow has one job with four steps: checkout, setup-uv, `uv sync --locked`, `uv run ruff check .`, then `uv run pytest` (two checks as two separate steps, so the log shows which one failed). A non-zero exit from either step fails the job, and so the run. Triggers are `push` limited to `main` and `pull_request` with no filter.

The live behaviour (a real run on a real PR) cannot be proven by a worker, because workers may not push. A stdlib-only pytest test that checks the workflow file, plus `actionlint` (already installed), is the strongest local proof.

**Primary recommendation:** Write `.github/workflows/ci.yml` as below (actions pinned by commit SHA, `permissions: contents: read`, `uv sync --locked`), add `tests/test_ci_workflow.py` using only the standard library, and run `actionlint` once by hand.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Trigger on push to main and on PR | CI platform (GitHub Actions) | — | Set by the `on:` block in the workflow file |
| Run lint and tests | CI runner | — | Runs the same `uv run` commands as local dev |
| Fail the run on lint or test failure | CI runner | — | Default step behaviour: non-zero exit fails the job |
| Local proof of workflow shape | Test suite (`tests/`) | actionlint (manual) | Workers cannot push, so shape is checked from the file |

## Standard Stack

### Core
| Component | Version | Purpose | Why Standard |
|-----------|---------|---------|--------------|
| `actions/checkout` | v7.0.1 = `3d3c42e5aac5ba805825da76410c181273ba90b1` | Get the repo | Official GitHub action. Latest release, published 2026-07-20 [VERIFIED: `gh api repos/actions/checkout/releases/latest`; tag resolves to a commit, not a tag object] |
| `astral-sh/setup-uv` | v10.4.2 = `36300bab3f61b84e19f32b6bd26b7897f3c7e951` | Install uv, cache downloads | Official Astral action. Latest release, published 2026-12-03 [VERIFIED: `gh api repos/astral-sh/setup-uv/releases/latest`; tag resolves to a commit] |
| `ubuntu-latest` runner | — | Run the job | Default hosted runner [ASSUMED] |

Notes on `setup-uv` v10.4.2 inputs, read from its `action.yml` at that tag [VERIFIED: raw.githubusercontent.com/astral-sh/setup-uv/v10.4.2/action.yml]:
- `enable-cache` defaults to `"auto"`: caching is on for GitHub-hosted runners, except release, tag push, `pull_request_target`, and `workflow_run` events. So no cache option is needed. Do not set one.
- `cache-dependency-glob` already includes `**/uv.lock` and `**/pyproject.toml`. No change needed.
- `python-version` sets `UV_PYTHON`. Use `"3.11"` (the floor of `requires-python = ">=3.11"`, [VERIFIED: pyproject.toml:5]).
- There is no floating `v10` tag: `gh api .../git/ref/tags/v10` returned 404 [VERIFIED this session]. Pin the full version or the SHA. Do not write `@v10`.
- `checkout` has a `v7` floating tag, but pin the SHA for consistency.

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `uv sync --locked` | `uv sync --frozen` | `--frozen` uses the lock without checking it. `--locked` also fails if `uv.lock` is out of date with `pyproject.toml`. `--locked` is stricter, and it passes today [VERIFIED: ran `uv sync --locked` this session]. Use `--locked`. |
| Plain `uv sync` | — | Plain `uv sync` can silently rewrite the lock in CI. Avoid. |
| Python matrix (3.11, 3.12, 3.13) | single version | Out of scope for the ticket. One version is enough. |
| `ruff-action` | `uv run ruff check .` | Extra action, extra supply-chain surface. The ticket says `ruff check`; reuse the project command. |

`uv sync` installs the `dev` dependency group by default, so pytest and ruff are present [CITED: docs.astral.sh/uv/concepts/projects/sync/ — default groups include `dev`; also consistent with README's `uv sync` then `uv run pytest`]. The pytest run in this session confirms `uv sync` gives a working dev environment.

## Package Legitimacy Audit

No Python or npm packages are installed by this phase. The two GitHub Actions above are first-party (`actions/*` by GitHub, `astral-sh/*` by the uv/ruff maintainers), confirmed through the GitHub releases API this session. They are pinned by commit SHA. If the planner decides to add PyYAML (see option B below), it must run `gsd_run query package-legitimacy check --ecosystem pypi pyyaml` first.

**Packages removed due to SLOP:** none
**Packages flagged SUS:** none

## Architecture Patterns

### System Architecture Diagram

```
 push to main ──┐
                ├─> GitHub Actions: workflow "CI" ─> job "check" (ubuntu-latest)
 pull_request ──┘                                      │
                                                       v
                     checkout ─> setup-uv (uv + cache, UV_PYTHON=3.11)
                                          │
                                          v
                              uv sync --locked   (fails if uv.lock stale)
                                          │
                                          v
                              uv run ruff check .  ── non-zero ──> job fails ──> run fails
                                          │ zero
                                          v
                              uv run pytest        ── non-zero ──> job fails ──> run fails
                                          │ zero
                                          v
                                   job passes ──> run passes
```

### Recommended Project Structure
```
.github/workflows/ci.yml     # the workflow (new)
tests/test_ci_workflow.py    # local proof of the workflow shape (new)
```

### Pattern 1: The workflow file
**What:** One workflow, one job, plain steps, no `continue-on-error`.
**Example** (SHAs and versions from the table above; the job and step names are the planner's choice, keep them stable once the test asserts on them):
```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
        with:
          python-version: "3.11"
      - run: uv sync --locked
      - name: Ruff
        run: uv run ruff check .
      - name: Pytest
        run: uv run pytest
```
Trigger semantics [ASSUMED, standard GitHub behaviour]: `pull_request` with no filter fires on `opened`, `synchronize`, `reopened` for PRs against any base branch. `push` with `branches: [main]` fires only for pushes to `main`. This matches the ticket ("other branches' push triggers" are out of scope).

### Anti-Patterns to Avoid
- **`continue-on-error: true` or `|| true` on the ruff or pytest step:** the run would pass when a check fails.
- **`paths:` / `branches-ignore:` filters on `pull_request`:** the spec says every pull request.
- **`ruff format`, coverage, matrix, deploy steps, new lint rules:** out of scope.
- **`@v10` for setup-uv:** the tag does not exist.
- **Plain `uv sync` in CI:** may rewrite the lock instead of failing on drift.
- **`pull_request_target`:** runs with write token and secrets on fork PRs. Not needed.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Installing uv and caching | Manual `curl | sh` and `actions/cache` | `astral-sh/setup-uv` | Cache key and prune are handled by the action |
| Workflow syntax checking | Custom YAML validator | `actionlint` (installed at `/opt/homebrew/bin/actionlint`, 1.7.12) | Knows the Actions schema, expression syntax and action inputs |
| Failing the run on a check | Custom exit-code logic | Default step behaviour | A non-zero exit already fails the step and the job |

## Common Pitfalls

### Pitfall 1: Floating-tag assumption for setup-uv
**What goes wrong:** `uses: astral-sh/setup-uv@v10` fails to resolve and the run errors before any check runs.
**How to avoid:** Use the SHA or `@v10.4.2`. **Warning sign:** "unable to find version" in the first run.

### Pitfall 2: A test that passes while the workflow is broken
**What goes wrong:** A shape test passes, but the YAML has a syntax error the test's text matching ignores.
**How to avoid:** Run `actionlint .github/workflows/ci.yml` once as part of the task verification. Final proof is the live run after the engine pushes.

### Pitfall 3: PyYAML `on:` becomes `True`
**What goes wrong:** If a YAML 1.1 parser such as PyYAML is used, the unquoted key `on` loads as boolean `True`, so `doc["on"]` raises `KeyError` [ASSUMED: well-known PyYAML behaviour; not run here because PyYAML is not installed].
**How to avoid:** Only matters for option B below: read `doc.get(True, doc.get("on"))`. Option A (text checks) avoids it. Do not quote `"on"` in the workflow to work around the parser; GitHub accepts the unquoted key and actionlint expects it.

### Pitfall 4: Stale lock file
**What goes wrong:** Someone edits `pyproject.toml` without `uv lock`; `uv sync --locked` fails in CI. This is intended behaviour, not a bug.

### Pitfall 5: Cache is not an acceptance criterion
The cache step may log a warning on a cold cache. That does not fail the run. Do not add `ignore-nothing-to-cache` or other flags.

## Code Examples

### Local proof test, option A (recommended): stdlib only, no new dependency
`tests/test_ci_workflow.py`. Reads the file as text and asserts structure with regular expressions. No new dependency, no change to `pyproject.toml` or `uv.lock`.
```python
import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "ci.yml"


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _on_block(text: str) -> str:
    # The top-level "on:" block runs until the next top-level key.
    m = re.search(r"^on:\s*\n((?:[ \t]+.*\n|\n)*)", text, re.MULTILINE)
    assert m, "no top-level on: block"
    return m.group(1)


def test_triggers_push_main_and_pull_request():
    block = _on_block(_text())
    assert re.search(r"^  push:\s*\n\s+branches:\s*\[\s*main\s*\]", block, re.MULTILINE)
    assert re.search(r"^  pull_request:", block, re.MULTILINE)
    # no filters that would narrow "every pull request"
    pr = block.split("pull_request:", 1)[1]
    assert not re.search(r"^\s+(branches|branches-ignore|paths|paths-ignore):", pr, re.MULTILINE)


def test_runs_ruff_check_and_pytest():
    text = _text()
    assert re.search(r"^\s+run:\s*uv run ruff check \.\s*$", text, re.MULTILINE)
    assert re.search(r"^\s+run:\s*uv run pytest\s*$", text, re.MULTILINE)


def test_failures_are_not_swallowed():
    text = _text()
    assert "continue-on-error" not in text
    assert "|| true" not in text
```
Trade-off: text checks are less robust than a parsed document (a reformat such as flow-style `on: {push: ...}` would need a test update). Keep the workflow in the exact block style shown so the test stays simple.

### Option B: parse YAML with PyYAML (stronger, but adds a dev dependency)
Needs `uv add --dev pyyaml`, which edits `pyproject.toml` and `uv.lock` and needs network. That is a change beyond "do only what the ticket asks", though it does serve the "every change comes with tests" rule. If chosen: `doc = yaml.safe_load(text); on = doc.get(True, doc.get("on"))` (Pitfall 3), assert `on["push"]["branches"] == ["main"]`, `"pull_request" in on`, and walk `doc["jobs"][*]["steps"]` for `run` values equal to `uv run ruff check .` and `uv run pytest` with no `continue-on-error` key on those steps. PyYAML is NOT currently a dependency [VERIFIED: `import yaml` raised `ModuleNotFoundError` in the project venv; pyproject.toml:6 `dependencies = []`, :9 dev group is `pytest>=8`, `ruff>=0.6`].

**Recommendation: option A.** It is the least invasive: no dependency, no lock change, no network. The cost is a slightly less robust test. If the planner prefers option B, mark it as a decision for the user, because it touches `pyproject.toml` and `uv.lock`. (A third path, `uv run --with pyyaml`, does not work inside pytest and is not recommended.)

### actionlint (manual, once; not a pytest test)
```bash
actionlint .github/workflows/ci.yml   # prints nothing and exits 0 when the file is valid
```
`actionlint` 1.7.12 is installed at `/opt/homebrew/bin/actionlint` [VERIFIED: `which actionlint` and `actionlint --version` this session]. Do not make a pytest test depend on it: the CI runner and other machines may not have it, and a skip would weaken the suite.

### Negative proof of "fails when ruff/pytest fails" (optional, local, throwaway)
In a scratch copy, add a failing test and a lint error, and confirm the exact commands from the workflow exit non-zero (`uv run pytest; echo $?`, `uv run ruff check .; echo $?`). This proves the commands, not GitHub's handling. GitHub's handling (non-zero exit fails the step and job) is documented default behaviour [ASSUMED].

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| `actions/setup-python` + `pip install` | `astral-sh/setup-uv` + `uv sync --locked` | One action, lock-checked, built-in cache |
| Floating tags (`@v4`) | Full-SHA pins with a version comment | Supply-chain safety |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `ubuntu-latest` is an acceptable runner | Standard Stack | Low: tests are pure Python |
| A2 | `pull_request` with no filter fires on opened/synchronize/reopened for any base branch | Pattern 1 | Low: this is the documented default |
| A3 | PyYAML loads unquoted `on` as `True` | Pitfall 3 | Low: only relevant to option B |
| A4 | A non-zero step exit fails the job and the run | Negative proof | Very low: core Actions behaviour |
| A5 | Option A (no new dependency) is acceptable to the user | Code Examples | Low-medium: the user may prefer a real YAML parse; flag in the plan |

## Open Questions

1. **Option A or B for the local proof test?**
   - Known: PyYAML is absent; adding it changes `pyproject.toml` and `uv.lock`.
   - Recommendation: option A. Flag the trade-off in the plan summary.
2. **Does the repo's default branch protection require a named status check?**
   - Not in scope. Job name `check` (workflow `CI`) appears as the status check `CI / check`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | local verification | yes | 0.13.8 | — |
| Python 3.11+ | local verification | yes (venv in repo) | — | — |
| ruff | local verification | yes | 0.17.6 | — |
| actionlint | optional syntax check | yes | 1.7.12 | skip; test A still runs |
| PyYAML | option B only | no | — | option A |
| Push access / live Actions run | live proof | no (workers may not push) | — | confirmed by the engine after push |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest >=8 (dev group) [VERIFIED: pyproject.toml:9] |
| Config file | `pyproject.toml` `[tool.pytest.ini_options] testpaths = ["tests"]` [VERIFIED: pyproject.toml:18-19] |
| Quick run command | `uv run pytest tests/test_ci_workflow.py -q` |
| Full suite command | `uv run pytest && uv run ruff check .` |

### Acceptance Criteria to Checks
| Criterion | Local automated check | Command | Live only? |
|-----------|----------------------|---------|-----------|
| Starts on every push to main | `test_triggers_push_main_and_pull_request` asserts `push` with `branches: [main]` | `uv run pytest tests/test_ci_workflow.py -q` | Actual start: confirmed by the engine's first push to `main` |
| Starts on every PR | same test asserts `pull_request` with no branch/path filter | same | Actual start: confirmed by the PR the engine opens (a run appears in the Actions tab / `gh pr checks`) |
| Fails if ruff reports an error | `test_runs_ruff_check_and_pytest` (step exists with exact command) + `test_failures_are_not_swallowed` (no `continue-on-error`, no `|| true`); throwaway negative run of `uv run ruff check .` exits non-zero | pytest plus the scratch check | Red run on a PR with a lint error: optional, live |
| Fails if pytest reports a failure | same two tests; throwaway negative `uv run pytest` exits non-zero | same | Red run on a PR with a failing test (the spec's scenario): optional, live |
| Passes when both pass | `uv sync --locked && uv run ruff check . && uv run pytest` exits 0 locally; `actionlint` exits 0 | those commands | Green run on the engine's own PR: the final proof |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_ci_workflow.py -q`
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** full suite green, `actionlint` clean, then live PR run green after the engine pushes.

### Wave 0 Gaps
- [ ] `tests/test_ci_workflow.py` does not exist yet; it is the only new test file.
- No framework install needed (pytest present). The new test file must itself pass `ruff check` (line length 100, [VERIFIED: pyproject.toml:21-22]).

## Security Domain

`security_enforcement` is enabled, ASVS level 1 [VERIFIED: .planning/config.json `security_enforcement: true`, `security_asvs_level: 1`].

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth surface |
| V3 Session Management | no | — |
| V4 Access Control | yes (CI token) | `permissions: contents: read` at workflow level, least privilege |
| V5 Input Validation | no | No user input; workflow has no `${{ github.event.* }}` interpolation into `run:` |
| V6 Cryptography | no | — |
| V14 Config / supply chain | yes | Pin actions by full commit SHA; `persist-credentials: false`; no secrets |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Compromised or retagged third-party action | Tampering | Full-SHA pins with version comment; first-party actions only |
| Over-privileged `GITHUB_TOKEN` | Elevation of privilege | `permissions: contents: read` |
| Fork PR runs with secrets / write token | Information disclosure | Use `pull_request`, not `pull_request_target`; define no secrets |
| Token left in `.git/config` after checkout | Information disclosure | `persist-credentials: false` |
| Script injection via event fields in `run:` | Tampering | Do not interpolate `${{ ... }}` event data into `run:` (none used) |
| Runaway job | Denial of service | `timeout-minutes: 10` |

No secrets are needed anywhere in this phase.

## Sources

### Primary (HIGH confidence)
- `openspec/changes/add-search-core/specs/ci/spec.md` (CI-001 full text, read this session)
- `pyproject.toml`, `.planning/config.json`, `tests/test_package.py`, `README.md` (read this session)
- GitHub releases and refs API via `gh api` for `actions/checkout` and `astral-sh/setup-uv` (versions, publish dates, SHAs, missing `v10` tag)
- `astral-sh/setup-uv` v10.4.2 `action.yml` (inputs and defaults)
- Local runs: `uv sync --locked`, `uv run ruff check .`, `uv run pytest -q`, `actionlint --version`, `import yaml`

### Secondary (MEDIUM confidence)
- docs.astral.sh uv sync docs (dev group installed by default), confirmed in practice by local run

### Tertiary (LOW confidence)
- Training knowledge of Actions trigger semantics and PyYAML `on` handling (A2, A3, A4)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, versions and SHAs verified live
- Architecture: HIGH, tiny single-file workflow
- Pitfalls: MEDIUM-HIGH, PyYAML gotcha not run locally

**Research date:** 2026-12-06
**Valid until:** 2026-12-20 (action releases move quickly; re-check the SHAs if planning slips)
