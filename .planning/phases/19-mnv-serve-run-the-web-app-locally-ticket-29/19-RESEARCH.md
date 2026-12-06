# Phase 19: mnv serve: run the web app locally (ticket 29) - Research

**Researched:** 2026-12-06
**Domain:** Python CLI (argparse) + uvicorn launching an existing FastAPI app
**Confidence:** HIGH

No CONTEXT.md exists for this phase (unattended run, no discuss step). The ticket 29 scope in the phase brief is the source of truth and is treated as locked.

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md. Locked scope comes from ticket 29 (phase brief):

### Locked Decisions
- Add `mnv serve [--host 127.0.0.1] [--port 8000]` as an argparse subparser in `src/mnv/cli.py`, next to `index` and `search`.
- It serves the existing app with uvicorn, using the saved index in `./index` (fixed path, no option).
- Default host is 127.0.0.1 only. A non-local host only if the user passes `--host`.
- Add uvicorn to `pyproject.toml` and `uv.lock` (pre-approved by the ticket author).
- One test: the command builds the app and calls uvicorn with the right host/port (mock `uvicorn.run`). Assert defaults 127.0.0.1/8000 and one custom pair.
- No other changes.
- Acceptance: new test passes; full suite passes; `uv lock --check` consistent; optional manual check that `mnv serve` answers on http://127.0.0.1:8000.

### Claude's Discretion
- Import placement, test mechanics, exact uvicorn specifier, return-code handling.

### Deferred Ideas (OUT OF SCOPE)
- `--reload`, `--workers`, an `--index` option, TLS, README docs, port-range validation beyond `type=int` (put any of these in a new ticket).
</user_constraints>

<phase_requirements>
## Phase Requirements

No new requirement IDs. The ticket serves API-001, API-002, WEB-001..003 (openspec/changes/add-web-ui). Their text lives in `openspec/changes/add-web-ui/specs/{api,web}/spec.md`; the planner must list those, plus `proposal.md`, in `<canonical_refs>` and must not restate them.

| ID | Description | Research Support |
|----|-------------|------------------|
| (none new) | Tooling follow-up: run the existing app locally | `uvicorn.run(app, host=, port=)` + `create_app(DEFAULT_INDEX_DIR)` |
</phase_requirements>

## Summary

The change is small: one new subparser, one handler, one dependency, one test, one existing test updated. `mnv.api.create_app(index_dir)` already returns a `FastAPI` and never touches disk at build time, so the handler is `uvicorn.run(create_app(DEFAULT_INDEX_DIR), host=args.host, port=args.port)` followed by `return 0`. [VERIFIED: src/mnv/api.py:247 `def create_app(index_dir: Path = DEFAULT_INDEX_DIR) -> FastAPI:`; src/mnv/index.py:22 `DEFAULT_INDEX_DIR = Path("index")`]

uvicorn 0.55.0 (released 2026-11-28, requires Python >=3.11, deps `click>=7.0`, `h11>=0.8`; everything else is under the `standard` extra) resolves cleanly into the existing lock. A dry-run on a scratch copy (not the repo) reported exactly two additions: `click v8.5.1` and `uvicorn v0.55.0`. `h11 0.16.0` is already locked. [VERIFIED: `uv lock --dry-run` on a scratch copy; PyPI JSON for uvicorn 0.55.0]

The one ripple: `tests/test_console_script.py:23` asserts `data["project"]["dependencies"] == ["fastapi>=0.165.2"]`. It must become the exact two-item list. That keeps the assertion exact (not weaker), which CLAUDE.md requires.

**Primary recommendation:** Add `"uvicorn>=0.55.0"` after fastapi in `pyproject.toml`, run `uv lock`, update the exact-list assertion, import `uvicorn` and `create_app` at module top of `cli.py`, add `_run_serve`, and add one parametrized test that replaces `uvicorn.run` with a recording fake via `monkeypatch.setattr`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Parse `serve` args, choose host/port | CLI (`mnv.cli`) | — | All commands are argparse subparsers here |
| Build the ASGI app | API (`mnv.api.create_app`) | — | Already exists; CLI only calls it |
| Run the HTTP server | uvicorn (process) | — | Single process, blocking call |
| Read the index | API request handlers | — | Index loads per request; serve never reads disk |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| uvicorn | 0.55.0 (specifier `>=0.55.0`) | ASGI server for the FastAPI app | The server FastAPI docs use; named in the ticket [VERIFIED: PyPI JSON, uv lock dry-run] |

Use plain `uvicorn`, no `[standard]` extra. The extra pulls httptools, uvloop, watchfiles, websockets, pyyaml and python-dotenv, which the project does not need. [VERIFIED: PyPI `requires_dist` for 0.55.0, all of those carry `extra == "standard"`]

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `uvicorn[standard]` | plain `uvicorn` | Extra is faster but adds six packages and native wheels; against "keep it small" |
| hypercorn/granian | uvicorn | Ticket names uvicorn |

**Installation (executor, in this order):**
```bash
# 1. edit pyproject.toml dependencies to:  "fastapi>=0.165.2", "uvicorn>=0.55.0",
uv lock          # rewrites uv.lock; existing pins are kept (only click and uvicorn are added)
uv sync          # installs into .venv so tests can import uvicorn
uv lock --check  # must print "Resolved N packages" and exit 0
```
CI runs `uv sync --locked` [VERIFIED: .github/workflows/ci.yml:24], so a stale `uv.lock` fails CI. The lock must be committed together with `pyproject.toml`.

Specifier style: `fastapi>=0.165.2` equals the locked version (lower bound = locked version). Follow that: `uvicorn>=0.55.0`.

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| uvicorn | PyPI | first release 2017-06-05, 205 releases | not reported by seam | github.com/Kludex/uvicorn | SUS (reasons: `too-new`, `unknown-downloads`) | Flagged; pre-approved by ticket 29 |
| click (transitive) | PyPI | long-lived | — | pallets/click | not checked (transitive, pulled by uvicorn) | Approved by lock resolution |

`gsd_run query package-legitimacy check --ecosystem pypi uvicorn` returned SUS only because the newest release (0.55.0) was published 8 days ago and the seam has no download data. The project itself is old and well known. No postinstall script (`postinstall: null`). [VERIFIED: seam output]

**Packages removed due to SLOP verdict:** none
**Packages flagged SUS:** uvicorn. The planner should record that ticket 29 explicitly pre-approves adding uvicorn and treat the `checkpoint:human-verify` as satisfied by the ticket text (unattended run). If the owner wants to avoid a release under 30 days old, 0.54.0 (2026-09-25) is the previous release, but `>=0.54.0` would still lock 0.55.0; pinning the older one needs `==0.54.0`, which departs from the project's `>=` style. Recommendation: keep `>=0.55.0` and note it in the PR.

## Architecture Patterns

### Flow
```
argv -> argparse (subparsers: index | search | serve)
   serve: --host (str, default "127.0.0.1"), --port (int, default 8000)
        -> _run_serve(args)
             app = create_app(DEFAULT_INDEX_DIR)      # builds, no disk read
             uvicorn.run(app, host=args.host, port=args.port)   # blocks until Ctrl-C
             return 0
   per request: handlers load ./index (missing -> existing 503)
```

### Recommended change (cli.py)
```python
import uvicorn

from mnv.api import create_app
...
    serve_parser = subparsers.add_parser("serve", help="run the web app on this machine")
    serve_parser.add_argument("--host", default="127.0.0.1", help="address to bind (default: 127.0.0.1)")
    serve_parser.add_argument("--port", type=int, default=8000, help="port to listen on (default: 8000)")
    ...
    if args.command == "serve":
        return _run_serve(args)
...
def _run_serve(args) -> int:
    uvicorn.run(create_app(DEFAULT_INDEX_DIR), host=args.host, port=args.port)
    return 0
```
Keep the `search` branch and the fallthrough to `_run_index` as is; add the `serve` branch before the fallthrough (the existing code treats anything not `search` as `index`, so `serve` must be tested explicitly or it would run the index handler and crash on `args.folder`). [VERIFIED: src/mnv/cli.py:26-28 `if args.command == "search": return _run_search(args)` / `return _run_index(args)`]

Also update the module docstring only if needed; it names IDX-001 and SRCH-001. Do not add requirement text.

### 2. uvicorn.run signature
`uvicorn.run(app, *, host: str = '127.0.0.1', port: int = 8000, uds=None, fd=None, loop='auto', ..., reload: bool = False, reload_dirs=None, ..., workers: int | None = None, ..., log_level=None, access_log: bool = True, proxy_headers: bool = True, ...) -> None`. `app` is positional, everything after is keyword-only. [VERIFIED: `inspect.signature(uvicorn.run)` on uvicorn 0.55.0, module `uvicorn.main`]

Pass `host` and `port` as keywords. Do not pass `reload`, `workers`, or a string import path; passing the app object directly is what keeps `reload` off and `create_app` called exactly once.

### Import placement
Put `import uvicorn` and `from mnv.api import create_app` at module top of `cli.py`.
- Test patching then works with `monkeypatch.setattr(uvicorn, "run", fake)` or `monkeypatch.setattr("mnv.cli.uvicorn.run", fake)`: both change the same module attribute, and the handler looks up `uvicorn.run` at call time.
- A lazy import inside the handler also works with `setattr(uvicorn, "run", ...)` but not with `mnv.cli.uvicorn` or `mnv.cli.create_app` (name absent on the module until called). Module-top is simpler and more patchable.
- Cost: `mnv index` / `mnv search` now import fastapi and uvicorn on startup (some tens of ms). Accepted; no behaviour change. No circular import: `mnv.api` imports `mnv.index`, `mnv.search`, `mnv.web`, none import `mnv.cli`. [VERIFIED: src/mnv/api.py:9-21 imports]

### Port and host validation, return codes
- `--port` with `type=int` is enough: a non-integer gives argparse exit 2 with usage on stderr (same mechanism the console-script test already relies on, `test_console_script_usage_error_exits_2`).
- `main()` returns an `int` and the console script passes it to `sys.exit`; index/search return 0 on success, 1 on a handled `mnv: error:`. `serve` returns 0 after `uvicorn.run` returns (normal shutdown on Ctrl-C). [VERIFIED: src/mnv/cli.py:15-57]
- Behaviour of unhandled cases, observed with uvicorn 0.55.0 on a scratch script:
  - Port already in use: uvicorn logs `[Errno 48] error while attempting to bind ... address already in use`, then raises `SystemExit(3)`. The process exits 3 with a clear message. No handling needed.
  - Port out of range (e.g. 70000): `OverflowError: bind(): port must be 0-65535` traceback. This is a known rough edge, not covered by the ticket. Do not add validation (ticket: "No other changes"; a validator would need its own tests). Note it as a possible follow-up ticket.
  [VERIFIED: ran `uvicorn.run` on 70000 and on an occupied port in a scratch dir]

### Anti-Patterns to Avoid
- `uvicorn.run("mnv.api:create_app", factory=True, ...)`: string import path, harder to assert in the test, tempts `reload`.
- Adding `--reload`, `--workers`, `--index`, `--log-level`: out of scope.
- Reading or validating `./index` in `serve`: the app already returns the existing 503 when the index is missing; the spec behaviour must not change.
- Defaulting `--host` to `0.0.0.0`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTTP server | `http.server` / own socket loop | `uvicorn.run` | ASGI, signals, graceful shutdown |
| Arg parsing | manual `sys.argv` | existing argparse subparsers | Same pattern as `index`/`search` |
| Port check | pre-bind socket probe | let uvicorn exit 3 | Race-free |

## Common Pitfalls

### Pitfall 1: `serve` falls into the `index` branch
**What goes wrong:** `main()` ends with `return _run_index(args)` for anything not `search`; forgetting a `serve` branch makes `mnv serve` raise `AttributeError: folder`.
**How to avoid:** explicit `if args.command == "serve": return _run_serve(args)`. The new test catches it.

### Pitfall 2: Stale dependency-list test
**What goes wrong:** `tests/test_console_script.py::test_entry_point_declared` fails after adding uvicorn.
**How to avoid:** change line 23 to `assert data["project"]["dependencies"] == ["fastapi>=0.165.2", "uvicorn>=0.55.0"]`. Order must match the order in `pyproject.toml`. Do not loosen to `in`/subset.

### Pitfall 3: `uv.lock` out of sync
**What goes wrong:** CI `uv sync --locked` fails.
**How to avoid:** run `uv lock`, then `uv lock --check`; commit both files together. Do not hand-edit `uv.lock`.

### Pitfall 4: Real server started in a test
**What goes wrong:** the test blocks forever or binds a port.
**How to avoid:** replace `uvicorn.run` before calling `main`; assert it was called once.

### Pitfall 5: Patching the wrong name
**What goes wrong:** `monkeypatch.setattr("mnv.cli.run", ...)` fails, because the code uses `uvicorn.run` (attribute access), not `from uvicorn import run`.
**How to avoid:** patch `uvicorn.run` on the module object.

## Code Examples

### The test (tests/test_cli_serve.py, new file, one test function)
Existing CLI tests call `main([...])` directly with `monkeypatch` and `capsys` and use no `unittest.mock`; they use `monkeypatch.setattr` for fakes. [VERIFIED: grep of tests/ shows only `monkeypatch.setattr(...)` fakes, e.g. tests/test_cli_index.py:150, test_index.py:217] Follow that style.

```python
"""Tests for mnv serve (ticket 29): the command runs the existing app with uvicorn.

The requirement text of the pages and API it serves lives in openspec/changes/add-web-ui/specs/.
"""

import pytest
import uvicorn
from fastapi import FastAPI

from mnv import cli
from mnv.cli import main
from mnv.index import DEFAULT_INDEX_DIR


@pytest.mark.parametrize(
    ("argv", "host", "port"),
    [
        (["serve"], "127.0.0.1", 8000),
        (["serve", "--host", "0.0.0.0", "--port", "9001"], "0.0.0.0", 9001),
    ],
)
def test_serve_runs_uvicorn_with_host_and_port(monkeypatch, argv, host, port):
    runs = []
    monkeypatch.setattr(uvicorn, "run", lambda app, **kwargs: runs.append((app, kwargs)))
    built = []
    real_create_app = cli.create_app
    monkeypatch.setattr(
        cli, "create_app", lambda index_dir: built.append(index_dir) or real_create_app(index_dir)
    )

    assert main(argv) == 0

    assert built == [DEFAULT_INDEX_DIR]
    assert len(runs) == 1
    app, kwargs = runs[0]
    assert isinstance(app, FastAPI)
    assert kwargs == {"host": host, "port": port}
```
Notes for the planner:
- Both cases are one test function (ticket asks for "one test"). A non-local custom host is used only as a string; nothing binds.
- `built == [DEFAULT_INDEX_DIR]` proves the app is built from `./index` (`Path("index")`) without touching disk. `isinstance(app, FastAPI)` proves the object passed is the real app. `kwargs == {"host": ..., "port": ...}` pins keyword passing; if the executor passes them positionally the lambda signature fails, so keep keywords.
- Simpler alternative if the lambda wrapper feels heavy: `monkeypatch.setattr(cli, "create_app", fake)` returning a sentinel `object()` and assert `runs == [(sentinel, {...})]`. Either is acceptable; pick one and keep the assertions exact.
- Also assert nothing on stdout is not needed; `serve` prints nothing itself.

### Existing test to update
```python
# tests/test_console_script.py:23
assert data["project"]["dependencies"] == ["fastapi>=0.165.2", "uvicorn>=0.55.0"]
```
[VERIFIED: tests/test_console_script.py:23 `assert data["project"]["dependencies"] == ["fastapi>=0.165.2"]`]

### Optional manual check (not a test)
```bash
uv run mnv index data && uv run mnv serve &   # then
curl -s "http://127.0.0.1:8000/api/search?q=outage"   # JSON list
# stop with Ctrl-C / kill; exit status is 0 on SIGINT
```
Run in a temp copy or remove `index/` afterwards so no generated files are committed (check `.gitignore` before staging).

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `uvicorn.run("module:app", reload=True)` for dev | pass app object, no reload for a fixed local tool | n/a | Simpler, testable |

**Deprecated/outdated:** none relevant.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Importing fastapi+uvicorn at CLI module top costs only tens of ms for `mnv index`/`search` (not measured) | Import placement | Slightly slower startup; no behaviour change |
| A2 | Treating the SUS flag on uvicorn as satisfied by the ticket's explicit pre-approval | Package Legitimacy Audit | Owner may want a manual check of the 8-day-old release |
| A3 | SIGINT shutdown exit status 0 (uvicorn handles Ctrl-C gracefully and `run` returns) | Return codes | Only affects the optional manual check, not tests |

## Open Questions

1. **Port range validation (`--port 70000` gives a traceback).**
   - What we know: uvicorn raises OverflowError; port in use exits 3 cleanly.
   - Recommendation: out of scope; mention in the PR as a possible follow-up ticket.
2. **README mention of `mnv serve`.**
   - Ticket says "No other changes"; README currently only lists `uv run pytest` / `uv run ruff check .`. Recommendation: do not edit README; follow-up ticket.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | lock/sync/tests | yes | 0.13.8 | — |
| Python | runtime | yes | >=3.11 (scratch used CPython 3.12.16) | — |
| PyPI network | `uv lock` / `uv sync` (dev time only) | yes | — | none; the product itself makes no network calls |
| uvicorn in `.venv` | tests | no (not in uv.lock yet) | — | `uv sync` after the lock update |

Current state: `uv lock --check` passes before changes (`Resolved 24 packages`); `uvicorn` is absent from `uv.lock`. [VERIFIED: grep of uv.lock, `uv lock --check`]

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (dev group `pytest>=8`), `testpaths = ["tests"]` |
| Config file | pyproject.toml `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/test_cli_serve.py tests/test_console_script.py -x` |
| Full suite command | `uv run pytest` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ticket 29 | `mnv serve` builds app from ./index and calls `uvicorn.run(app, host=, port=)`; defaults 127.0.0.1/8000 and custom pair | unit | `uv run pytest tests/test_cli_serve.py -x` | no, Wave 0 (new file) |
| ticket 29 | dependency list is exactly fastapi + uvicorn | unit | `uv run pytest tests/test_console_script.py::test_entry_point_declared -x` | yes, edit line 23 |
| ticket 29 | lock consistent with pyproject | check | `uv lock --check` | n/a |
| ticket 29 | lint clean | check | `uv run ruff check .` | n/a |
| API-001/002, WEB-001..003 | unchanged | existing tests | `uv run pytest` | yes |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_cli_serve.py tests/test_console_script.py -x`
- **Per wave merge / phase gate:** `uv run pytest && uv run ruff check . && uv lock --check`
- Optional manual: `mnv serve` answers on http://127.0.0.1:8000 (not automated; no network in tests).

### Wave 0 Gaps
- [ ] `tests/test_cli_serve.py` — covers ticket 29
- [ ] `uvicorn` installed in `.venv` (`uv sync` after `uv lock`) — tests import it

## Security Domain

ASVS level 1, `security_block_on: high` (from .planning/config.json).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | App has no login; local tool |
| V3 Session Management | no | No sessions |
| V4 Access Control | yes (network exposure) | Default bind 127.0.0.1; non-local host only when the user passes `--host` |
| V5 Input Validation | yes | `--port` `type=int` (argparse); request inputs already validated in `mnv.api` (unchanged) |
| V6 Cryptography | no | No TLS; plain HTTP on loopback |
| V14 Configuration | yes | No `--reload`, no `--workers`, no env-file; pinned lower bound for uvicorn, locked in uv.lock |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Accidental exposure on all interfaces | Information Disclosure | Default `127.0.0.1`; never default to `0.0.0.0`; user must pass `--host` explicitly (an unauthenticated app on a LAN would expose meeting transcripts) |
| Dev features enabled in a served app (reload watches files, extra process) | Tampering / EoP | Pass the app object, no `reload`, no `workers` |
| Test binds a real port or makes network calls | Information Disclosure | Fake `uvicorn.run`; the test never opens a socket |
| New dependency supply chain | Tampering | Plain `uvicorn` (2 runtime deps: click, h11), locked with hashes in uv.lock, SUS flag recorded and covered by ticket pre-approval |
| Query text in access log | Information Disclosure | uvicorn access log prints request lines (including `?q=`) to stdout of the local terminal only; accepted for a local tool, no log file written |
| Proxy-header spoofing | Spoofing | uvicorn trusts `X-Forwarded-*` only from 127.0.0.1 by default (`forwarded_allow_ips` default); app does not use client IP; leave default [ASSUMED: default value of forwarded_allow_ips not re-checked this session] |

Add a `<threat_model>` to the PLAN with at least: T-19-01 non-local exposure (mitigate: default 127.0.0.1, test asserts default), T-19-02 reload/workers (mitigate: not passed, test asserts kwargs are exactly host and port), T-19-03 supply chain (accept with ticket pre-approval, lock committed).

## Project Constraints (from CLAUDE.md)

- Keep it small and deterministic: no API keys, no network calls, no embeddings. (The server listens locally; tests make no network calls.)
- Every change comes with tests. Never skip or weaken a test. (Update `test_console_script.py:23` to an exact two-item list.)
- Do only what the ticket asks; extra ideas go in a new ticket. (No README, no port validation, no options beyond `--host`/`--port`.)
- PRs and code comments in English.
- PRC-001: only UI paths need a screenshot. `src/mnv/cli.py`, `pyproject.toml`, `uv.lock`, and `tests/` are not in `UI_PATH_GLOBS` (`src/mnv/templates/**`, `src/mnv/static/**`, `src/mnv/web.py`, `src/mnv/web/**`, `**/*.html`, `**/*.css`, `**/*.js`), so the media check does not trigger. [VERIFIED: .github/scripts/check_pr_media.py:12-20]
- Requirements live only in `openspec/`; GSD never edits it. Implement through GSD. After the milestone PR merges: `openspec archive <id> --yes` (orchestrator concern, not this phase's plan).
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .`. Ruff line length is 100 [VERIFIED: pyproject.toml `line-length = 100`]; keep the `add_argument` lines within 100 columns (wrap them).
- No project skills found (`.claude/skills`, `.agents/skills` absent).

## Sources

### Primary (HIGH confidence)
- Repo files read this session: src/mnv/cli.py, src/mnv/api.py (create_app), src/mnv/index.py:20-22, pyproject.toml, tests/test_console_script.py, tests/test_cli_search.py, tests/test_cli_index.py, .github/scripts/check_pr_media.py, .planning/config.json, STATE.md, ROADMAP.md (Phase 19)
- PyPI JSON for uvicorn (version 0.55.0, `requires_python >=3.11`, `requires_dist`, release dates)
- `inspect.signature(uvicorn.run)` on uvicorn 0.55.0 (run in an isolated scratch env)
- `uv lock --dry-run` on a scratch copy of pyproject/uv.lock (repo files untouched)
- Behaviour probes of `uvicorn.run` (port in use -> SystemExit 3; port 70000 -> OverflowError)

### Secondary / Tertiary
- none

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — version, deps and lock impact confirmed by tooling
- Architecture: HIGH — tiny change, all touched code read
- Pitfalls: HIGH — each reproduced or read in source

**Research date:** 2026-12-06
**Valid until:** 2026-12-20 (fast-moving release cadence; re-run `uv lock` resolution if the executor starts later and a newer uvicorn appears, the `>=0.55.0` bound still holds)
