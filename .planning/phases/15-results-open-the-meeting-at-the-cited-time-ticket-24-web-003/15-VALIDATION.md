---
phase: "15"
slug: "results-open-the-meeting-at-the-cited-time-ticket-24-web-003"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 15 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 with `fastapi.testclient.TestClient` (httpx2) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest tests/test_web.py tests/test_web_meeting.py -q` |
| **Full suite command** | `uv run pytest -q && uv run ruff check .` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_web.py tests/test_web_meeting.py -q`
- **After every plan wave:** Run `uv run pytest -q && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

Filled by the planner per task (see 15-RESEARCH.md "Acceptance checks -> tests").

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 15-01-01 | 01 | 1 | WEB-003 | T-15-01 | meeting id quoted (`safe=""`) and escaped in href; fragment from int only | unit | `uv run pytest tests/test_web.py tests/test_web_meeting.py -q` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements. (`PageParser` in `tests/test_web.py` gains an `<a href>` collector inside the phase.)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Browser scrolls the target line into view and shows the highlight; PR media | WEB-003, PRC-001 | Fragment never reaches the server; no browser test framework allowed (D-07) | Save the meeting page body for a long meeting, open `file://…/meeting.html#t-<s>` in a browser, screenshot; see 15-RESEARCH.md "Manual check that produces the PR screenshot" |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
