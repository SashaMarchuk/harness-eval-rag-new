---
phase: 19-mnv-serve-run-the-web-app-locally-ticket-29
verified: 2026-12-06T08:05:00Z
status: human_needed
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
overrides_applied: 0
human_verification:
  - test: "Decide on plan prohibition 1 (test tier). The plan says uvicorn.run gets only the app plus host and port, and the test asserts the keyword dict is exactly {host, port}. Review fix 0101211 (WR-01) added workers=1 at src/mnv/cli.py:79, and the test now asserts {host, port, workers: 1} at tests/test_cli_serve.py:63."
    expected: "Either accept workers=1 (it forces one in-process server, so it is the opposite of a multi-process option) by adding the override below, or ask for it to be removed."
    why_human: "The prohibition's literal text is broken, but its intent (no reload, no multi-process) still holds. Only a person can accept the deviation; a verifier must not write its own override."
  - test: "Decide on behaviour added beyond ticket 29. Review fixes ad13a25 (CR-01, reject empty --host, src/mnv/cli.py:42-43), ad5f7a0 (WR-02, reject --port outside 0..65535, src/mnv/cli.py:44-45) and 0101211 (WR-01, workers=1) add input validation and a uvicorn option the ticket did not ask for."
    expected: "Either accept the additions as part of a safe serve command, or move them to a new ticket and keep this PR to the ticket's scope."
    why_human: "19-RESEARCH.md:147 said 'Do not add validation (ticket: No other changes)' and the SUMMARY listed port validation as a follow-up ticket. CLAUDE.md says 'Do only what the ticket asks. Put extra ideas in a new ticket.' File scope is clean, so this is a scope judgment, not a file-scope failure."
---

# Phase 19: mnv serve: run the web app locally (ticket 29) Verification Report

**Phase Goal:** `mnv serve [--host 127.0.0.1] [--port 8000]` runs the existing FastAPI app (`mnv.api.create_app`, saved index in ./index) with uvicorn, so the API-001, API-002 and WEB-001..003 pages can be used from the repo. Adds uvicorn to pyproject.toml and uv.lock.
**Verified:** 2026-12-06T08:05:00Z
**Status:** human_needed
**Re-verification:** No (initial verification)

All five ticket 29 criteria are met with code, test and live-run evidence. Two items need a person to decide. Both come from review fixes that went past the plan and the ticket: `workers=1` and extra input validation.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | AC1: `mnv serve` with no options builds the app with `mnv.api.create_app` from ./index and starts uvicorn on 127.0.0.1:8000 | VERIFIED | `src/mnv/cli.py:31-36` sets defaults `127.0.0.1` and `8000`. `src/mnv/cli.py:41-46` dispatches to `_run_serve`. `src/mnv/cli.py:79` is `uvicorn.run(create_app(DEFAULT_INDEX_DIR), host=args.host, port=args.port, workers=1)`. Test case `argv0` (`["serve"]`) passes and asserts host `127.0.0.1`, port `8000` (`tests/test_cli_serve.py:19,63`). |
| 2 | AC2: `--host` and `--port` override the defaults | VERIFIED | Test case `argv1` (`--host 0.0.0.0 --port 9001`) passes with exactly those values, and the port is an int (`type=int`, `src/mnv/cli.py:35`). The live smoke test ran `mnv serve --port 64662`, and uvicorn logged `Uvicorn running on http://127.0.0.1:64662`. |
| 3 | AC3: the app uses the saved index in ./index, with no index-path option | VERIFIED | `DEFAULT_INDEX_DIR = Path("index")` (`src/mnv/index.py:22`). The test asserts `create_app` got `Path("index")` (`tests/test_cli_serve.py:57`) and that uvicorn got that same app object (`tests/test_cli_serve.py:61`). `grep -c "serve_parser.add_argument(" src/mnv/cli.py` = 2 (only `--host` and `--port`). `mnv serve --help` shows only `[-h] [--host HOST] [--port PORT]`. The live run, started from a scratch directory, served results from that directory's `index/`. |
| 4 | AC4: uvicorn is a declared dependency, and uv.lock matches | VERIFIED | `pyproject.toml:8` `"uvicorn>=0.55.0",`. `uv lock --check` prints `Resolved 26 packages in 4ms`, exit 0. The lock diff adds only `click 8.5.1` and `uvicorn 0.55.0` (with hashes), plus the mini-mnv dependency entries. No existing pin changed. |
| 5 | AC5: a test mocks `uvicorn.run` and checks the command builds the app and calls uvicorn with the expected host and port | VERIFIED | `tests/test_cli_serve.py:31-34` replaces `uvicorn.run` with a recording fake through monkeypatch. Lines 37-45 wrap `cli.create_app` to record what it builds. Lines 55-63 assert one build from `Path("index")`, one uvicorn call with the same FastAPI object, and the expected host and port. `uv run pytest tests/test_cli_serve.py -v`: 6 passed. |
| 6 | Scope: the diff touches only src/mnv/cli.py, pyproject.toml, uv.lock, tests and .planning files | VERIFIED (file level) | `git diff --name-only main...HEAD -- . ':(exclude).planning'` lists exactly `pyproject.toml`, `src/mnv/cli.py`, `tests/test_cli_serve.py`, `tests/test_console_script.py`, `uv.lock`. `git diff --quiet main...HEAD -- openspec/ README.md` exits 0. The branch base equals current main (`2732b72`). Behaviour-level scope is a human item (see below). |
| 7 | CLAUDE.md: no test was skipped or weakened | VERIFIED | The only changed existing test is `tests/test_console_script.py:23`. `git diff --numstat` shows `1 1`. It stays an exact list equality and gains the uvicorn item: `== ["fastapi>=0.165.2", "uvicorn>=0.55.0"]`. No `skip` or `xfail` in either test file. All other test changes are additions. |
| 8 | Suite and lint are green | VERIFIED | `uv run pytest -q`: `401 passed in 2.78s`. `uv run ruff check .`: `All checks passed!` |

**Score:** 8/8 truths verified (0 present, behavior-unverified)

The plan's truths AC1, AC2 and AC5 also say "keyword arguments exactly {host, port}", "2 passed" and "exactly one test function". Ticket wording is the contract, so the table uses it. The plan's narrower wording is no longer literally true after review fixes. That drift is covered under Prohibitions and Human Verification.

### Prohibitions (plan must_haves.prohibitions)

| # | Statement (short) | Tier | Disposition | Evidence |
|---|-------------------|------|-------------|----------|
| P1 | Only app + host + port go to uvicorn.run; the test asserts exactly {host, port} | test | FLAGGED (unverified, human review) | `src/mnv/cli.py:79` passes `workers=1` (commit 0101211, WR-01). `tests/test_cli_serve.py:63` asserts `{"host", "port", "workers": 1}`. No reload, import string or factory flag is passed, so the intent holds, but the literal text does not. |
| P2 | Default host is 127.0.0.1 | test | VERIFIED | `src/mnv/cli.py:32`; case `argv0` asserts `127.0.0.1`; the live log showed `http://127.0.0.1:64662`. |
| P3 | No serve option besides --host and --port | test | VERIFIED | `grep -c "serve_parser.add_argument(" src/mnv/cli.py` = 2. |
| P4 | No edits to openspec/ or README.md | test | VERIFIED | `git diff --quiet main...HEAD -- openspec/ README.md` exit 0. |
| P5 | No existing test skipped, loosened or deleted | test | VERIFIED | `git diff --numstat main...HEAD -- tests/test_console_script.py` = `1 1`; exact equality kept. |

**Suggested override for P1** (only if a person accepts it; the verifier did not add it):

```yaml
overrides:
  - must_have: "MUST NOT pass anything to uvicorn.run except the built app object plus the host and port keywords"
    reason: "workers=1 pins uvicorn to one in-process server even when WEB_CONCURRENCY is set; it adds no reload or multi-process behaviour"
    accepted_by: "{name}"
    accepted_at: "{ISO timestamp}"
```

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/cli.py` | serve subcommand and `_run_serve` | VERIFIED | `def _run_serve(args) -> int:` at line 78; called from `main` at line 46. |
| `tests/test_cli_serve.py` | the ticket 29 test with uvicorn.run faked | VERIFIED (manual; tool reported a stale pattern) | `verify.artifacts` reported `Missing pattern: def test_serve_runs_uvicorn_with_host_and_port(`. The function was renamed to `test_serve_validates_options_and_runs_uvicorn` during the review fixes. The file has 63 lines and one test function with 6 cases, and all 6 pass. It is substantive and wired, not a stub. I made this call by hand and did not apply the tool's STUB mapping. |
| `pyproject.toml` | uvicorn declared | VERIFIED | line 8 |
| `uv.lock` | uvicorn and click locked | VERIFIED | `uv lock --check` exit 0 |
| `tests/test_console_script.py` | exact two-item dependency list | VERIFIED | line 23 |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| src/mnv/cli.py | src/mnv/api.py | `_run_serve` passes `create_app(DEFAULT_INDEX_DIR)` to uvicorn.run | WIRED (manual); tool: PARTIAL | The plan regex expects the call without `, workers=1`. The actual call at `src/mnv/cli.py:79` still passes the built app. The live run served `/` and `/api/search`. |
| src/mnv/cli.py | src/mnv/index.py | `DEFAULT_INDEX_DIR` import | WIRED | `src/mnv/cli.py:17` |
| tests/test_cli_serve.py | src/mnv/cli.py | monkeypatch of `uvicorn.run` and `cli.create_app`, then `main(argv)` | WIRED | `tests/test_cli_serve.py:34,45,53` |
| pyproject.toml | uv.lock | `uv lock` | WIRED | `uv lock --check` exit 0 |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `mnv serve` → `/api/search` | search hits | `create_app(Path("index"))` loads `./index/index.json` on each request | Yes: `q=outage` returned `2026-11-17-incident-retro` | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `uv run pytest -q` | `401 passed in 2.78s` | PASS |
| Lint | `uv run ruff check .` | `All checks passed!` | PASS |
| Lock matches pyproject | `uv lock --check` | `Resolved 26 packages in 4ms`, exit 0 | PASS |
| Serve test | `uv run pytest tests/test_cli_serve.py -v` | 6 passed (defaults, override, port 0, empty host, -1, 65536) | PASS |
| Help text | `uv run mnv serve --help` | `usage: mnv serve [-h] [--host HOST] [--port PORT]` | PASS |
| Live smoke | In a scratch copy of `data/`: `mnv index data`, then `.venv/bin/mnv serve --port 64662` in the background (PID 52766) | serve.log: `Uvicorn running on http://127.0.0.1:64662`; `GET / HTTP/1.1" 200 OK` (HTML page titled "Search meetings"); `GET /api/search?q=x` → `[]`, HTTP 200; `GET /api/search?q=outage` → JSON hits, HTTP 200 | PASS |
| Clean stop | `kill -TERM 52766` (exact PID), `wait` | `wait=143`; `kill -0` then failed; log shows `Finished server process [52766]` | PASS |
| Commits exist | `verify.commits 6ce7c62 96557e6 ad13a25 0101211 ad5f7a0 060f737` | all valid | PASS |

The worktree stayed clean after the smoke test (`git status --short` was empty).

### Probe Execution

Step 7c skipped: the phase declares no probe scripts, and there is no `scripts/*/tests/probe-*.sh`.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| (none) | 19-01 | The plan has `requirements: []`. Ticket 29 is a tooling follow-up that serves API-001, API-002 and WEB-001..003 from openspec/changes/add-web-ui. | n/a | `.planning/REQUIREMENTS.md` maps no IDs to phase 19, so there are no orphaned requirements. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| src/mnv/cli.py | 42-45, 79 | Behaviour beyond the ticket (input validation, `workers=1`) | Warning | Human decision; see Human Verification item 2. |
| 19-01-SUMMARY.md | n/a | Stale claims: "397 passed", "2 cases", keyword dict "exactly {host, port}", old test name | Info | The SUMMARY predates the review fixes. The code and REVIEW-FIX.md are the current truth. |

There are no TBD, FIXME, XXX, TODO or HACK markers in the changed files.

### Human Verification Required

#### 1. Accept or reject `workers=1` (plan prohibition P1)

**Test:** Read `src/mnv/cli.py:79` and `tests/test_cli_serve.py:63`.
**Expected:** Either add the override above, or ask for `workers=1` to be removed and the exact `{host, port}` assertion restored.
**Why human:** A test-tier prohibition whose literal text is broken must not pass silently, even when its intent still holds.

#### 2. Accept or move the extra validation (behaviour scope)

**Test:** Review commits ad13a25 (empty `--host` rejected), ad5f7a0 (`--port` outside 0..65535 rejected) and 0101211 (`workers=1`).
**Expected:** Either accept them as part of this ticket, or move them to a new ticket.
**Why human:** The research (19-RESEARCH.md:147) and the SUMMARY's follow-up list said to leave validation out. CLAUDE.md says "Do only what the ticket asks". The additions are small and tested, so this is a scope call for the owner.

### Gaps Summary

There are no blocking gaps. Every ticket 29 criterion is met, and the live server serves the page and the API from ./index. File-level scope is clean, and no existing test was weakened. The status is `human_needed` because a code-review fix loop added behaviour the plan had ruled out. That loop also broke one test-tier prohibition's literal text. A person should accept those changes (or ask for them to be removed) before the PR merges.

---

_Verified: 2026-12-06T08:05:00Z_
_Verifier: Claude (gsd-verifier)_
