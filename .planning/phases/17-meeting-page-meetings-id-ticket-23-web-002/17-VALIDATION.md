---
phase: "17"
slug: "meeting-page-meetings-id-ticket-23-web-002"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 17 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 with `fastapi.testclient.TestClient` (httpx2) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest tests/test_web_meeting.py tests/test_api_meeting.py -q` |
| **Full suite command** | `uv run pytest -q && uv run ruff check .` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_web_meeting.py tests/test_api_meeting.py -q`
- **After every plan wave:** Run `uv run pytest -q && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

To be filled by the planner from the PLAN.md task ids. Requirement-to-test map (from 17-RESEARCH.md):

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| WEB-002 | Title and every utterance with speaker and `hh:mm:ss`, in order (sample `2026-11-10-product-review`) | integration | `uv run pytest tests/test_web_meeting.py -q` | ❌ W0 | ⬜ pending |
| WEB-002 / D-05 | Unknown id gives HTML 404 | integration | `uv run pytest tests/test_web_meeting.py -q` | ❌ W0 | ⬜ pending |
| D-04 | Missing title falls back to meeting id | integration | `uv run pytest tests/test_web_meeting.py -q` | ❌ W0 | ⬜ pending |
| D-07 | Missing/damaged index gives 503 with fixed message | integration | `uv run pytest tests/test_web_meeting.py -q` | ❌ W0 | ⬜ pending |
| D-08 | Markup in title, speaker, text is escaped | integration | `uv run pytest tests/test_web_meeting.py -q` | ❌ W0 | ⬜ pending |
| D-01 | JSON contract unchanged | existing | `uv run pytest tests/test_api_meeting.py tests/test_api.py -q` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_web_meeting.py` — tests for WEB-002, D-04, D-05, D-07, D-08

Framework: existing infrastructure; no install needed.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Screenshot of the page in the PR | PRC-001 | Visual evidence for the PR; produced in ui-check/ship steps | Run the app on the sample index, open `/meetings/2026-11-10-product-review`, take a screenshot |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
