---
phase: "15"
slug: "results-open-the-meeting-at-the-cited-time-ticket-24-web-003"
status: draft
nyquist_compliant: true
wave_0_complete: true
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

Filled by the planner per task (see 15-01-PLAN.md; ticket check mapping in its verification section).

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 15-01-01 | 01 | 1 | WEB-003 | T-15-01, T-15-03 | meeting id quoted (`safe=""`) and escaped in href; fragment and li id from int only | unit (TestClient, tracer link-follow + replacement no-links test) | `uv run pytest tests/test_web.py::test_result_link_opens_the_cited_line_of_its_meeting tests/test_web.py::test_root_and_no_match_pages_have_no_links_and_each_result_has_one -q` (2 passed), then `uv run pytest tests/test_web.py tests/test_web_meeting.py -q` (45 passed) | ✅ (files exist; tests added in task) | ⬜ pending |
| 15-01-02 | 01 | 1 | WEB-003 | T-15-01, T-15-02, T-15-03 | `a b#c%d?e<i>&"y` id gives the exact percent-encoded href starting with `/meetings/`; ids are `t-<data-seconds>` only | unit (TestClient: scenario 00:01:02, two lines of one meeting, first of each second, sample anchors, highlight rule, empty cases, quoted id) | `uv run pytest tests/test_web.py tests/test_web_meeting.py -q` (54 passed) | ✅ (files exist; tests added in task) | ⬜ pending |
| 15-01-03 | 01 | 1 | WEB-003 (PRC-001 media) | T-15-05, T-15-SC | no install; pyproject.toml and uv.lock unchanged; screenshots show sample data only | phase gate + screenshot files | `uv run pytest && uv run ruff check .` (293 passed); `git diff --quiet "$(git merge-base origin/main HEAD)" -- pyproject.toml uv.lock openspec/ src/mnv/search.py src/mnv/index.py src/mnv/chunking.py src/mnv/ingest.py src/mnv/cli.py tests/test_api.py tests/test_api_meeting.py`; four `ui-check/15-*.png` files each > 10000 bytes | ❌ ui-check/ created in task | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements. (`PageParser` in `tests/test_web.py` gains an `<a href>` collector inside the phase.)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Browser scrolls the target line into view and shows the highlight; PR media | WEB-003, PRC-001 | Fragment never reaches the server; no browser test framework allowed (D-07) | 15-01 Task 3: save TestClient pages to a scratch folder, then `playwright screenshot --channel chrome --viewport-size "900,700" --wait-for-timeout 500 "file://<page>.html#t-<s>" <png>` into `ui-check/`; the executor looks at each PNG and records what it shows. The file-size check is automated; the "in view and highlighted" judgment is by eye. |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references (none: pytest, TestClient and both page parsers exist)
- [x] No watch-mode flags
- [x] Feedback latency < 10s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
