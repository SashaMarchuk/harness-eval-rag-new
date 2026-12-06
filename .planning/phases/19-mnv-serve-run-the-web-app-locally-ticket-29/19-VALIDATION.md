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
| 19-01-* | 01 | 1 | ticket 29 | T-19-01 / T-19-02 | Default bind 127.0.0.1; uvicorn.run gets only host and port | unit | `uv run pytest tests/test_cli_serve.py -x -q` | ❌ W0 | ⬜ pending |
| 19-01-* | 01 | 1 | ticket 29 | T-19-03 | Dependency list exact: fastapi + uvicorn | unit | `uv run pytest tests/test_console_script.py::test_entry_point_declared -x -q` | ✅ (edit line 23) | ⬜ pending |
| 19-01-* | 01 | 1 | ticket 29 | T-19-03 | uv.lock matches pyproject.toml | check | `uv lock --check` | n/a | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_cli_serve.py` — ticket 29 serve command test
- [ ] `uvicorn` installed in `.venv` (`uv lock` then `uv sync`)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `mnv serve` answers on http://127.0.0.1:8000 | ticket 29 (optional check) | Tests make no network calls and open no socket | Build `./index` with `uv run mnv index data`, run `uv run mnv serve`, open http://127.0.0.1:8000, stop the server by its PID |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
