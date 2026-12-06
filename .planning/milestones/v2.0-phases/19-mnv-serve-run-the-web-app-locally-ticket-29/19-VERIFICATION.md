---
phase: 19-mnv-serve-run-the-web-app-locally-ticket-29
verified: 2026-12-06T07:36:41Z
status: passed
score: 8/8 must-haves verified
covered_files:
  - ".planning/phases/19-mnv-serve-run-the-web-app-locally-ticket-29/19-01-PLAN.md"
  - ".planning/phases/19-mnv-serve-run-the-web-app-locally-ticket-29/19-01-SUMMARY.md"
  - "pyproject.toml"
  - "src/mnv/cli.py"
  - "tests/test_cli_serve.py"
  - "tests/test_console_script.py"
  - "uv.lock"
covered_digest: "v4:sha256:71b462b2de918419cddd845a25d58b204fc0afeb4bc37c7706632c54113a9f3a"
behavior_unverified: 0
overrides_applied: 2 # P1 (plan prohibition, not one of the 8 truths) and the behaviour-scope part of truth 6
overrides:
  - must_have: "MUST NOT pass anything to uvicorn.run except the built app object plus the host and port keywords: no import string, no factory flag, no auto-restart or multi-process options; the test asserts the keyword dict equals exactly {host, port}"
    reason: "Ticket 29, comment 9 by SashaMarchuk: '(1) workers=1: keep it ... Both came from code review and are harmless.' workers=1 pins uvicorn to one in-process server; no reload, import string or factory flag is passed. The test asserts exactly {host, port, workers: 1}."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
  - must_have: "Behaviour scope: no behaviour beyond ticket 29 (empty --host check, out-of-range --port check, workers=1 from review fixes ad13a25, ad5f7a0, 0101211)"
    reason: "Ticket 29, comment 9 by SashaMarchuk: '(2) the empty --host and out-of-range --port checks: keep them, small and tested.' The updated working brief now lists both in scope, plus the uvicorn and click lock change."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
re_verification:
  previous_status: human_needed
  previous_score: 8/8
  gaps_closed:
    - "Human item 1: workers=1 versus plan prohibition P1. Accepted by SashaMarchuk in ticket 29 comment 9; recorded as an override."
    - "Human item 2: empty --host and out-of-range --port checks plus workers=1 beyond ticket scope. Accepted by SashaMarchuk in ticket 29 comment 9; now in the working brief."
  gaps_remaining: []
  regressions: []
---

# Phase 19: mnv serve: run the web app locally (ticket 29) Verification Report

**Phase Goal:** `mnv serve [--host 127.0.0.1] [--port 8000]` runs the existing FastAPI app (`mnv.api.create_app`, saved index in ./index) with uvicorn, so the API-001, API-002 and WEB-001..003 pages can be used from the repo. Adds uvicorn to pyproject.toml and uv.lock.
**Verified:** 2026-12-06T07:36:41Z
**Status:** passed
**Re-verification:** Yes. The previous report had status human_needed with two human items. A person decided both in ticket 29 comment 9.

All five ticket 29 acceptance criteria are met. Every check was re-run fresh in this pass. The code is unchanged since the previous report. The two human items are now decided and recorded as overrides.

## What changed since the previous verification

- `git log --oneline cd39c53..HEAD` is empty. HEAD is still `cd39c53` (the previous report's own commit). `git diff --stat cd39c53 HEAD` is empty.
- The fingerprint over the covered files gives the same digest as before: `v4:sha256:71b462b2...a9f3a`. The code, tests, pyproject.toml and uv.lock are byte-identical to what was verified.
- Timestamp note: the previous report said `verified: 2026-12-06T08:05:00Z`, but its commit `cd39c53` was made at `2026-12-06T07:31:55Z` (UTC). That old time was wrong. This report's time comes from `date -u`.
- The only new input is the human decision. It is in ticket 29, comment 9, by SashaMarchuk (ticket snapshot `.harness/runs/20261206-065331-8f5324/orch/29/ticket.txt:99-100`):
  > Accepted, SashaMarchuk: (1) workers=1: keep it. (2) the empty --host and out-of-range --port checks: keep them, small and tested. Both came from code review and are harmless. I approve the pyproject.toml and uv.lock change (uvicorn plus its dependency click only). Verify can pass.
- The updated working brief (same file, lines 134-135) now says: keep `workers=1` and the empty `--host` and out-of-range `--port` checks, and add uvicorn and click only to pyproject.toml and uv.lock.

## Acceptance Criteria (ticket 29)

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| AC1 | `mnv serve` with no options builds the app and starts uvicorn on 127.0.0.1:8000 | VERIFIED | `src/mnv/cli.py:31-36` sets defaults `127.0.0.1` and `8000` (type int). `src/mnv/cli.py:41-46` sends `serve` to `_run_serve`. `src/mnv/cli.py:79`: `uvicorn.run(create_app(DEFAULT_INDEX_DIR), host=args.host, port=args.port, workers=1)`. Test case `argv0` (`["serve"]`) passes and asserts host `127.0.0.1`, port `8000` (`tests/test_cli_serve.py:19,63`). |
| AC2 | `--host` and `--port` override the defaults | VERIFIED | Test case `argv1` (`--host 0.0.0.0 --port 9001`) passes and asserts exactly those values (`tests/test_cli_serve.py:20,63`). Case `argv2` (`--port 0`) also passes. `uv run mnv serve --help` prints `usage: mnv serve [-h] [--host HOST] [--port PORT]`. |
| AC3 | The app uses the saved index in ./index | VERIFIED | `DEFAULT_INDEX_DIR = Path("index")` (`src/mnv/index.py:22`), imported at `src/mnv/cli.py:17`. The test asserts `create_app` got `Path("index")` (`tests/test_cli_serve.py:57`) and that uvicorn got the same app object (`tests/test_cli_serve.py:61`). No index-path option: `grep -c "serve_parser.add_argument(" src/mnv/cli.py` = `2`. The previous pass also ran a live server from a scratch `index/` and got real hits from `/api/search?q=outage`; the code is unchanged since then. |
| AC4 | uvicorn is a declared dependency in pyproject.toml, and uv.lock is updated to match | VERIFIED | `pyproject.toml:8` `"uvicorn>=0.55.0",`. `uv lock --check`: `Resolved 26 packages in 4ms`, exit 0. Package diff of uv.lock against main (name and version of every `[[package]]`): main has 24, branch has 26; the only lines added are `click 8.5.1` and `uvicorn 0.55.0`; no line removed or changed. The rest of the lock diff is the mini-mnv entry gaining `uvicorn` in `dependencies` and `requires-dist`. uvicorn's other dependency, `h11`, was already locked on main. This matches the approved "uvicorn plus its dependency click only". |
| AC5 | A test mocks `uvicorn.run` and checks that the command builds the app and calls uvicorn with the expected host and port | VERIFIED | `tests/test_cli_serve.py:30-33` replaces `uvicorn.run` with a recording fake via monkeypatch. Lines 36-43 wrap `cli.create_app` to record the build. Lines 55-63 assert one build from `Path("index")`, one uvicorn call with that same FastAPI object, and kwargs `{"host", "port", "workers": 1}`. `uv run pytest tests/test_cli_serve.py -v`: `6 passed in 0.21s`. |
| Check | New test passes | VERIFIED | `6 passed in 0.21s` (cases argv0-argv5: defaults, override, port 0, empty host, port -1, port 65536). |
| Check | Full suite `uv run pytest` passes | VERIFIED | `401 passed in 2.70s` |
| Check | `uv run ruff check .` | VERIFIED | `All checks passed!`, exit 0 |
| Check | `uv lock --check` | VERIFIED | `Resolved 26 packages in 4ms`, exit 0 |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | AC1: `mnv serve` with no options builds the app from ./index and starts uvicorn on 127.0.0.1:8000 | VERIFIED | See AC1 above. |
| 2 | AC2: `--host` and `--port` override the defaults | VERIFIED | See AC2 above. |
| 3 | AC3: the app uses the saved index in ./index, with no index-path option | VERIFIED | See AC3 above. |
| 4 | AC4: uvicorn is declared, and uv.lock matches (only uvicorn and click added) | VERIFIED | See AC4 above. |
| 5 | AC5: a test fakes `uvicorn.run` and checks the build plus host and port | VERIFIED | See AC5 above. |
| 6 | Scope: the diff touches only src/mnv/cli.py, pyproject.toml, uv.lock, tests and .planning files; extra behaviour is approved | VERIFIED (file level) + PASSED (override, behaviour level) | `git diff --name-only main...HEAD -- . ':(exclude).planning'` lists exactly `pyproject.toml`, `src/mnv/cli.py`, `tests/test_cli_serve.py`, `tests/test_console_script.py`, `uv.lock`. The branch base equals current main (`2732b72`). The empty `--host` check (`src/mnv/cli.py:42-43`), the port range check (`src/mnv/cli.py:44-45`) and `workers=1` (`src/mnv/cli.py:79`) are accepted by SashaMarchuk in ticket 29 comment 9 and are tested (cases argv3-argv5 and line 63). |
| 7 | CLAUDE.md: no test was skipped or weakened | VERIFIED | `git diff --numstat main...HEAD -- tests/test_console_script.py` = `1 1`. Line 23 stays an exact list equality: `== ["fastapi>=0.165.2", "uvicorn>=0.55.0"]`. No `skip` or `xfail` in either test file. |
| 8 | Suite and lint are green | VERIFIED | `401 passed in 2.70s`; `All checks passed!`; `uv lock --check` exit 0. |

**Score:** 8/8 truths verified (0 present, behavior-unverified)

### Prohibitions (plan must_haves.prohibitions)

| # | Statement (short) | Tier | Disposition | Evidence |
|---|-------------------|------|-------------|----------|
| P1 | Only app + host + port go to uvicorn.run; the test asserts exactly {host, port} | test | PASSED (override) | Override: workers=1 accepted by SashaMarchuk on 2026-12-06 (ticket 29 comment 9). `src/mnv/cli.py:79` passes `workers=1`; the test pins kwargs to exactly `{host, port, workers: 1}` (`tests/test_cli_serve.py:63`), so any other keyword would fail it. No reload, import string or factory flag is passed. |
| P2 | Default host is 127.0.0.1 | test | VERIFIED | `src/mnv/cli.py:32`; case `argv0` asserts `127.0.0.1`. |
| P3 | No serve option besides --host and --port | test | VERIFIED | `grep -c "serve_parser.add_argument(" src/mnv/cli.py` = `2`. `workers=1` is a fixed value in code, not a CLI option. |
| P4 | No edits to openspec/ or README.md | test | VERIFIED | `git diff --quiet 11d1840 -- openspec/ README.md` exit 0; `git diff --quiet main...HEAD -- openspec/ README.md` exit 0. |
| P5 | No existing test skipped, loosened or deleted | test | VERIFIED | `git diff --numstat main...HEAD -- tests/test_console_script.py` = `1 1`; exact equality kept. |

### Advisory (New Scope, Unevidenced)

None. No new-scope findings in this pass.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/cli.py` | serve subcommand and `_run_serve` | VERIFIED | `def _run_serve(args) -> int:` at line 78; called from `main` at line 46. |
| `tests/test_cli_serve.py` | the ticket 29 test with uvicorn.run faked | VERIFIED | 63 lines, one test function with 6 cases, all pass. The plan's pattern names the old function name `test_serve_runs_uvicorn_with_host_and_port`; review fixes renamed it to `test_serve_validates_options_and_runs_uvicorn`. Substantive and wired, not a stub. |
| `pyproject.toml` | uvicorn declared | VERIFIED | line 8 |
| `uv.lock` | uvicorn and click locked | VERIFIED | `uv lock --check` exit 0; only click and uvicorn added. |
| `tests/test_console_script.py` | exact two-item dependency list | VERIFIED | line 23 |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| src/mnv/cli.py | src/mnv/api.py | `_run_serve` passes `create_app(DEFAULT_INDEX_DIR)` to uvicorn.run | WIRED | `src/mnv/cli.py:16,79`. The plan's regex expects the call without `, workers=1`; the accepted override covers that. |
| src/mnv/cli.py | src/mnv/index.py | `DEFAULT_INDEX_DIR` import | WIRED | `src/mnv/cli.py:17` |
| tests/test_cli_serve.py | src/mnv/cli.py | monkeypatch of `uvicorn.run` and `cli.create_app`, then `main(argv)` | WIRED | `tests/test_cli_serve.py:33,43,53` |
| pyproject.toml | uv.lock | `uv lock` | WIRED | `uv lock --check` exit 0 |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `mnv serve` → `/api/search` | search hits | `create_app(Path("index"))` loads `./index/index.json` | Yes, per the previous pass's live run (`q=outage` returned `2026-11-17-incident-retro`). Not re-run here; the code is byte-identical (same fingerprint digest). | FLOWING |

### Behavioral Spot-Checks (re-run fresh in this pass)

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Serve test | `uv run pytest tests/test_cli_serve.py -v` | `6 passed in 0.21s` | PASS |
| Full suite | `uv run pytest -q` | `401 passed in 2.70s` | PASS |
| Lint | `uv run ruff check .` | `All checks passed!` (exit 0) | PASS |
| Lock matches pyproject | `uv lock --check` | `Resolved 26 packages in 4ms` (exit 0) | PASS |
| Lock package diff vs main | `diff` of `[[package]]` name/version lists, main vs branch | `> name = "click" version = "8.5.1"` and `> name = "uvicorn" version = "0.55.0"`; nothing removed or changed | PASS |
| Help text | `uv run mnv serve --help` | `usage: mnv serve [-h] [--host HOST] [--port PORT]` | PASS |
| No code change since last report | `git log --oneline cd39c53..HEAD`; `git diff --stat cd39c53 HEAD` | both empty | PASS |

### Probe Execution

Step 7c skipped: the phase declares no probe scripts, and there is no `scripts/*/tests/probe-*.sh`.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| (none) | 19-01 | The plan has `requirements: []`. Ticket 29 is a tooling follow-up that serves API-001, API-002 and WEB-001..003 from openspec/changes/add-web-ui. | n/a | `.planning/REQUIREMENTS.md` maps no IDs to phase 19, so there are no orphaned requirements. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| 19-01-SUMMARY.md | n/a | Stale claims: "397 passed", "2 cases", keyword dict "exactly {host, port}", old test name | Info | The SUMMARY predates the review fixes. The code and 19-REVIEW-FIX.md are the current truth. |

There are no TBD, FIXME, XXX, TODO or HACK markers in the changed files. The earlier "behaviour beyond the ticket" warning is resolved by the human decision.

### Human Verification Required

None. The plan has no deferred `<human-check>` blocks (`grep -n "human-check" 19-01-PLAN.md` finds nothing). Both earlier items were decided by SashaMarchuk in ticket 29 comment 9 and are recorded as overrides in the frontmatter.

### Gaps Summary

There are no gaps. Every ticket 29 criterion and check passes on a fresh run. The code has not changed since the previous report. The lock diff adds only uvicorn and click, as approved. The `workers=1` deviation from prohibition P1 and the extra input checks are accepted by the ticket author and covered by the test.

---

_Verified: 2026-12-06T07:36:41Z_
_Verifier: Claude (gsd-verifier)_
