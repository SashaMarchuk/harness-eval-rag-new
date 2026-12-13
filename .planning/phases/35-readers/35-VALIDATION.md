---
phase: "35"
slug: "readers"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-13"
---

# Phase 35 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source: 35-RESEARCH.md "Validation Architecture".

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (dev group `pytest>=8`; `addopts = "-m 'not model'"`) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest -q -x tests/test_ingest_formats.py tests/test_ingest_txt.py tests/test_ingest_vtt.py tests/test_ingest_read_transcript.py` |
| **Full suite command** | `uv run pytest -q && uv run ruff check .` |
| **Estimated runtime** | ~120 seconds (full suite) |

---

## Sampling Rate

- **After every task commit:** Run the quick run command plus any caller test file the task touched
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green and the PRC-001 screenshot committed
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

Filled by the planner per task (requirement → command), from the research map:

| Requirement | Test Type | Automated Command | File Exists | Status |
|-------------|-----------|-------------------|-------------|--------|
| SRC-005 | unit | `uv run pytest -q tests/test_ingest_formats.py -k "fixture or detect or forced or shapes"` | ❌ W0 | ⬜ pending |
| SRC-006 | unit | `uv run pytest -q tests/test_ingest_formats.py -k "label or reserved or clock"` | ❌ W0 | ⬜ pending |
| SRC-007 | unit | `uv run pytest -q tests/test_ingest_formats.py -k "words or encoding or ukrainian or merge or url"` | ❌ W0 | ⬜ pending |
| SRC-008 | unit | `uv run pytest -q tests/test_ingest_formats.py -k "header or title or date or cue_id"` | ❌ W0 | ⬜ pending |
| SRC-009 | unit | `uv run pytest -q tests/test_ingest_report.py` | ❌ W0 | ⬜ pending |
| ING-001 | unit | `uv run pytest -q tests/test_ingest_txt.py` | ✅ | ⬜ pending |
| ING-002 | unit + integration | `uv run pytest -q tests/test_ingest_vtt.py tests/test_cli_search.py tests/test_api.py tests/test_web_meeting.py tests/test_cli_semantic.py tests/test_store.py` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/fixtures/formats/*` — one synthetic fixture per reader + `*.expected.json`, and the 300-word unpunctuated Ukrainian fixture
- [ ] `tests/test_ingest_formats.py` — reader, label, lost-text, header/title/date tests
- [ ] `tests/test_ingest_report.py` — parse report tests
- [ ] `python-docx==1.2.0` dependency and the `tests/test_console_script.py` pinned list update

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Web page shows `Unknown` / `--:--:--` | ING-002 / PRC-001 | PR needs a screenshot | Serve synthetic meetings with `mnv serve`, capture the page with Playwright, commit the PNG and link it from the PR |
| Source `format`, `mnv add --format`, sync/add summary line | SRC-005 / SRC-009 | Commands belong to #77 | Pending on #77 |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
