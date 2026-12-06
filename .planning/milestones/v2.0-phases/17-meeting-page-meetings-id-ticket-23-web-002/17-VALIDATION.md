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

Filled from 17-01-PLAN.md (task ids `17-01-T1`..`17-01-T3`):

| Task | Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|------|-------------|----------|-----------|-------------------|-------------|--------|
| 17-01-T1 | WEB-002 / D-03 / D-06 | Title and every utterance with speaker and `hh:mm:ss`, in order (sample `2026-11-10-product-review`) | integration | `uv run pytest tests/test_web_meeting.py::test_meeting_page_shows_title_and_every_utterance_in_order -q` | ❌ W0 (created in T1) | ⬜ pending |
| 17-01-T1 | D-01 | Page shows the same data as `GET /api/meetings/<id>`; JSON contract unchanged | integration + existing | `uv run pytest tests/test_web_meeting.py::test_meeting_page_shows_the_meeting_api_data tests/test_api_meeting.py tests/test_api.py -q` | partly | ⬜ pending |
| 17-01-T2 | WEB-002 / D-05 | Unknown id gives HTML 404, id not echoed | integration | `uv run pytest tests/test_web_meeting.py::test_unknown_meeting_returns_html_404 -q` | ❌ W0 | ⬜ pending |
| 17-01-T2 | D-07 | Missing/damaged index gives HTML 503 with fixed message | integration | `uv run pytest tests/test_web_meeting.py::test_index_unavailable_returns_html_503 -q` | ❌ W0 | ⬜ pending |
| 17-01-T3 | D-08 | Markup in title, speaker, text and file stem is escaped | integration | `uv run pytest tests/test_web_meeting.py::test_transcript_markup_is_shown_as_text tests/test_web_meeting.py::test_meeting_id_in_fallback_title_is_escaped -q` | ❌ W0 | ⬜ pending |
| 17-01-T3 | D-04 | Missing title falls back to meeting id | integration | `uv run pytest tests/test_web_meeting.py::test_title_falls_back_to_meeting_id -q` | ❌ W0 | ⬜ pending |
| 17-01-T3 | D-03 edges | Transcript order, same-second lines separate, title-only meeting | integration | `uv run pytest tests/test_web_meeting.py::test_utterances_keep_transcript_order_not_time_order tests/test_web_meeting.py::test_same_second_utterances_stay_separate_in_file_order tests/test_web_meeting.py::test_title_only_meeting_shows_no_lines -q` | ❌ W0 | ⬜ pending |
| 17-01-T3 | WEB-002 / D-03 (ticket check 4) | 300-utterance meeting shown whole on one page, long text intact | integration | `uv run pytest tests/test_web_meeting.py::test_long_meeting_is_shown_whole_on_one_page -q` | ❌ W0 | ⬜ pending |
| 17-01-T3 | D-06 | Page loads nothing external | integration | `uv run pytest tests/test_web_meeting.py::test_meeting_page_loads_nothing_external -q` | ❌ W0 | ⬜ pending |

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
