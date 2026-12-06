---
phase: "18"
slug: "move-page-rendering-out-of-api-py-into-web-py-ticket-28"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 18 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 with fastapi.testclient.TestClient |
| **Config file** | pyproject.toml (`[tool.pytest.ini_options] testpaths = ["tests"]`) |
| **Quick run command** | `uv run pytest tests/test_api.py tests/test_api_meeting.py tests/test_web.py tests/test_web_meeting.py tests/test_page_layout.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run the quick run command and `uv run ruff check .`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

From 18-01-PLAN.md (one plan, wave 1, three tasks):

| Task | Plan | Wave | Requirement / AC | Threat Ref | Test Type | Automated Command | File Exists | Status |
|------|------|------|------------------|------------|-----------|-------------------|-------------|--------|
| 18-01-T1 (tracer) | 01 | 1 | AC2, AC3 (PRC-001 layout) | T-18-03 | new unit, red on base (2 failed, 4 passed) | `uv run pytest tests/test_page_layout.py -q` (expect 6 passed) | ❌ W0, created in T1 | ⬜ pending |
| 18-01-T1 (tracer) | 01 | 1 | WEB-001, WEB-002, WEB-003, API-001, API-002 | T-18-01, T-18-02 | existing integration | `uv run pytest tests/test_api.py tests/test_api_meeting.py tests/test_web.py tests/test_web_meeting.py -q` | ✅ | ⬜ pending |
| 18-01-T1 (tracer) | 01 | 1 | AC2, AC3, AC4 (one app, base route order) | T-18-04 | one-line assertion | route-order command in 18-01-PLAN.md Task 1 (prints `route-order-ok`) | ✅ | ⬜ pending |
| 18-01-T1/T2 | 01 | 1 | AC1 | T-18-01 | grep gate | `grep -cE` gate on src/mnv/api.py prints 0 (was 22) | ✅ | ⬜ pending |
| 18-01-T2 | 01 | 1 | No behaviour change (OD-2, /openapi.json included) | T-18-01, T-18-02, T-18-04 | one-off before/after capture | byte-identical command in 18-01-PLAN.md Task 2 (base from `git archive 2b024a6 src`; prints `BYTE-IDENTICAL-44`) | script written to `${TMPDIR:-/tmp}/mnv-p18-tools/`, outside the repo | ⬜ pending |
| 18-01-T2 | 01 | 1 | AC5 | — | git check + full suite | filtered `git diff --diff-filter=MDRTUXB 2b024a6 -- tests/` empty; `uv run pytest -q && uv run ruff check .` | ✅ | ⬜ pending |
| 18-01-T3 | 01 | 1 | AC6, PRC-001 | T-18-05, T-18-SC | real media check + PNG size | PRC-001 command in 18-01-PLAN.md Task 3 (prints `prc-001-ui-pr-ok`); PNG size loop (prints `pngs-ok`) | ✅ (check_pr_media.py) | ⬜ pending |

Source map (from 18-RESEARCH.md, Validation Architecture). Per OD-2 in 18-01-PLAN.md, the snapshot also covers /openapi.json, /docs and /redoc:

| Behavior | Requirement | Test Type | Automated Command | File Exists |
|----------|-------------|-----------|-------------------|-------------|
| Search page unchanged | WEB-001 | existing integration | `uv run pytest tests/test_web.py -q` | ✅ |
| Meeting page, 404 and 503 pages unchanged | WEB-002 | existing integration | `uv run pytest tests/test_web_meeting.py -q` | ✅ |
| Result link and anchor unchanged | WEB-003 | existing integration | `uv run pytest tests/test_web.py tests/test_web_meeting.py -q` | ✅ |
| JSON routes unchanged, still in api.py | API-001, API-002 | existing integration | `uv run pytest tests/test_api.py tests/test_api_meeting.py -q` | ✅ |
| Page route code lives in a UI path (src/mnv/web.py), JSON route code does not | ticket 28 / PRC-001 | new unit | `uv run pytest tests/test_page_layout.py -q` | ❌ W0 |
| Existing tests unchanged | ticket 28 | git check | `test -z "$(git diff --name-only --diff-filter=MDRTUXB 2b024a6 -- tests/)"` | ✅ |
| Responses byte-identical before and after | ticket 28 | one-off snapshot script | snapshot before/after, `diff -r` | script in 18-RESEARCH.md |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_page_layout.py` — layout test; page-route cases fail on base, pass after the move (18-01 Task 1, written before the source edit)
- [ ] Golden snapshot of responses: taken from base commit 2b024a6 via `git archive` inside the 18-01 Task 2 command, so it does not depend on when it runs and a verifier can repeat it

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Looking at the two screenshots | PRC-001 | Someone has to see that each PNG shows the page; the size gate only proves it is not blank | 18-01 Task 3 makes the PNGs automatically (TestClient pages, Playwright CLI with the Chrome channel) and gates them on size and on the real PRC-001 check. The executor opens each PNG and records what it shows in the SUMMARY |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
