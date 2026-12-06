---
phase: "13"
slug: "search-api-ticket-20-api-001"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 13 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source: 13-RESEARCH.md "Validation Architecture".

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 (locked) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.ruff]`) |
| **Quick run command** | `uv run pytest tests/test_api.py tests/test_search.py tests/test_index.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~3 seconds |

---

## Sampling Rate

- **After every task commit:** Run the quick run command and `uv run ruff check .`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite green and `uv sync --locked` green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

Filled by the planner's task IDs; rows by behaviour (API-001 = `openspec/changes/add-web-ui/specs/api/spec.md`).

| Task | Behaviour | Requirement | Test Type | Automated Command | File Exists | Status |
|------|-----------|-------------|-----------|-------------------|-------------|--------|
| 13-01-T1 | Spec scenario: `q=charged twice` → 200, first `meeting_id` `2026-11-03-weekly-sync` | API-001 | integration | `uv run pytest tests/test_api.py -k scenario -q` | ❌ W0 | ⬜ pending |
| 13-01-T2 | Six fields per result; top level is a list | API-001 (D-01, D-02, D-04) | integration | `uv run pytest tests/test_api.py -k fields -q` | ❌ W0 | ⬜ pending |
| 13-01-T2 | Title fallback to meeting id | API-001 (D-09) | integration | `uv run pytest tests/test_api.py -k title -q` | ❌ W0 | ⬜ pending |
| 13-02-T2 | No match → 200 `[]` | API-001 (D-03) | integration | `uv run pytest tests/test_api.py -k no_match -q` | ❌ W0 | ⬜ pending |
| 13-02-T2 | Missing/empty/blank `q` → 400 | API-001 (D-05) | integration | `uv run pytest tests/test_api.py -k bad_q -q` | ❌ W0 | ⬜ pending |
| 13-02-T3 | `k` default 5, 1..20 respected, invalid → 400 (never 422/500) | API-001 (D-06, D-10) | integration | `uv run pytest tests/test_api.py -k "k_" -q` | ❌ W0 | ⬜ pending |
| 13-01-T2 (old), 13-02-T1 | Missing/damaged/old index → 503 fixed message, no transcript/OS text; app starts | API-001 (D-11, D-08) | integration | `uv run pytest tests/test_api.py -k unavailable -q` | ❌ W0 | ⬜ pending |
| 13-02-T3 | `search(limit=)`; CLI still 5 | API-001 / SRCH-001 | unit | `uv run pytest tests/test_search.py tests/test_cli_search.py -q` | edit | ⬜ pending |
| 13-01-T2 | Index v2 with titles; deterministic builds | API-001 / IDX-001 | unit | `uv run pytest tests/test_index.py tests/test_cli_index.py -q` | edit | ⬜ pending |
| 13-02-T1 | Index built after the app started is served without restart (per-request load) | API-001 (D-07, D-11) | integration | `uv run pytest tests/test_api.py -k lazy -q` | ❌ W0 | ⬜ pending |
| 13-01-T1 | Dependencies: exact `fastapi>=` list, test client in dev group, lock from PyPI | API-001 | unit + shell | `uv run pytest tests/test_console_script.py -q` and `uv sync --locked` | edit | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_api.py` — new, covers the API-001 rows above
- [ ] Update `tests/test_index.py` and `tests/test_console_script.py` old-shape asserts to equal-strength new values
- [ ] Framework install: `uv add fastapi` and a dev test client (needs network once)

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
