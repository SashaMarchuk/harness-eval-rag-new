---
phase: "19"
slug: "mnv-serve-run-the-web-app-locally-ticket-29"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 19 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 (dev group) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest tests/test_cli_serve.py tests/test_console_script.py -x -q` |
| **Full suite command** | `uv run pytest -q && uv run ruff check . && uv lock --check` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_cli_serve.py tests/test_console_script.py -x -q`
- **After every plan wave:** Run `uv run pytest -q && uv run ruff check . && uv lock --check`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

Filled by the planner from 19-01-PLAN.md.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 19-01-01 | 01 | 1 | ticket 29 (AC1, AC3, AC5) | T-19-01 / T-19-02 / T-19-05 | `mnv serve` builds the app from Path("index"); uvicorn.run (faked) gets only host 127.0.0.1 and port 8000 | unit | `uv run pytest tests/test_cli_serve.py tests/test_console_script.py -q` (5 passed) | ❌ W0 (Task 1 creates tests/test_cli_serve.py) | ⬜ pending |
| 19-01-01 | 01 | 1 | ticket 29 (AC4) | T-19-03 / T-19-SC | Dependency list exact: fastapi + uvicorn; uv.lock adds only click and uvicorn | unit + check | `uv run pytest tests/test_console_script.py::test_entry_point_declared -q`; `uv lock --check`; `grep -c '^name = ' uv.lock` (24 to 26) | ✅ (edit line 23) | ⬜ pending |
| 19-01-02 | 01 | 1 | ticket 29 (AC2, AC5) | T-19-01 | `--host 0.0.0.0 --port 9001` reach uvicorn.run as keywords (port int); still exactly one test function | unit | `uv run pytest tests/test_cli_serve.py -q` (2 passed); `grep -c '^def test_' tests/test_cli_serve.py` (1) | ✅ after 19-01-01 | ⬜ pending |
| 19-01-03 | 01 | 1 | ticket 29 (checks) | T-19-03 / T-19-SC | Full suite, lint, lock and CI sync green; only the five plan files changed; openspec/ and README.md untouched | suite + check | `uv run pytest -q` (0 failed, 0 errors; 397 passed expected at 11d1840); `uv run ruff check .`; `uv lock --check`; `uv sync --locked`; name-only and numstat diff gates vs 11d1840; `git diff --quiet 11d1840 -- openspec/ README.md` | n/a | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_cli_serve.py` — ticket 29 serve command test
- [ ] `uvicorn` installed in `.venv` (`uv lock` then `uv sync`)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `mnv serve` answers on http://127.0.0.1:8000 | ticket 29 (optional check; 19-01-03, not blocking) | Tests make no network calls and open no socket | In a mktemp -d directory with a copy of data/, run `.venv/bin/mnv index data`. Check that port 8000 is free; skip if it is busy. Start the server in a subshell that changes into that directory and execs `.venv/bin/mnv serve`, and capture `$!` on the same line; do not use `uv run`. curl `/api/search?q=outage` with `--retry-connrefused`. Stop with `kill -TERM` on that exact PID, never pkill or killall, and do not assert exit 143. |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
