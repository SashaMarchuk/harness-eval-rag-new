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

Filled in by the planner from the PLAN.md tasks. Source map (from 18-RESEARCH.md, Validation Architecture):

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

- [ ] `tests/test_page_layout.py` — layout test; page-route cases fail on base, pass after the move
- [ ] Golden snapshot of responses captured on the unmodified tree before the first source edit

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Screenshot of search page and meeting page after the move | PRC-001 | PR media evidence | Run the app on a sample index, open `/?q=...` and `/meetings/<id>`, capture PNGs (ui-check / ship steps) |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
