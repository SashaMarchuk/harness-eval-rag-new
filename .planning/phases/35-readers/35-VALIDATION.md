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

Filled by the planner per task. Each task's PLAN `<verify>` is authoritative.

| Task | Requirements | Automated Command | File Exists | Status |
|------|--------------|-------------------|-------------|--------|
| 35-01 T1 | ING-002 | `uv run --offline --frozen pytest -q tests/test_null_display.py` | ❌ W0 | ⬜ pending |
| 35-01 T2 | ING-002 | `uv run --offline --frozen pytest -q tests/test_api.py tests/test_api_meeting.py` | ✅ | ⬜ pending |
| 35-01 T3 | ING-002 | `uv run --offline --frozen pytest -q tests/test_null_display.py tests/test_web.py tests/test_web_meeting.py tests/test_search.py tests/test_cli_search.py` | ❌ W0 | ⬜ pending |
| 35-02 T1-T2 | SRC-005..009, ING-001 | `uv run --offline --frozen pytest -q tests/test_ingest_speaker_lines.py` | ❌ W0 | ⬜ pending |
| 35-02 T3 | SRC-008, SRC-009 | `uv run --offline --frozen pytest -q tests/test_ingest_header.py tests/test_ingest_report.py tests/test_ingest_speaker_lines.py` | ❌ W0 | ⬜ pending |
| 35-03 T1 | SRC-005 | `uv lock --check --offline && uv run --offline --frozen pytest -q tests/test_docx_text.py tests/test_console_script.py` | ❌ W0 | ⬜ pending |
| 35-03 T2 | SRC-005, SRC-007 | `uv run --offline --frozen pytest -q tests/test_docx_text.py tests/test_no_local_paths.py` | ❌ W0 | ⬜ pending |
| 35-04 T1-T2 | SRC-005..009, ING-002 | `uv run --offline --frozen pytest -q tests/test_ingest_captions.py` | ❌ W0 | ⬜ pending |
| 35-04 T3 | SRC-005, SRC-007, SRC-009 | `uv run --offline --frozen pytest -q tests/test_ingest_segments.py tests/test_ingest_captions.py tests/test_ingest_speaker_lines.py` | ❌ W0 | ⬜ pending |
| 35-05 T1 | ING-001, ING-002, SRC-008, SRC-009 | `uv run --offline --frozen pytest -q tests/test_cli_search.py tests/test_index.py tests/test_ingest_read_transcript.py tests/test_cli_index.py` | ✅ | ⬜ pending |
| 35-05 T2 | ING-002, SRC-006, SRC-009 | `uv run --offline --frozen pytest -q tests/test_api_meeting.py tests/test_web_meeting.py tests/test_web.py tests/test_cli_search.py tests/test_cli_index.py` | ✅ | ⬜ pending |
| 35-06 T1 | ING-002 | `uv run --offline --frozen pytest -q tests/test_cli_semantic.py` | ✅ | ⬜ pending |
| 35-06 T2 | ING-002, SRC-007, SRC-009 | `uv run --offline --frozen pytest -q tests/test_store.py tests/test_cli_ingest.py` | ✅ | ⬜ pending |
| 35-06 T3 | SRC-008, ING-002 | `uv run --offline --frozen pytest -q tests/test_layers.py tests/test_meeting_layer.py tests/test_mcp_fetch_payload.py` | ✅ | ⬜ pending |
| 35-07 T1 | SRC-005, SRC-007, SRC-008 | `uv run --offline --frozen pytest -q tests/test_ingest_docx.py tests/test_docx_text.py` | ❌ W0 | ⬜ pending |
| 35-07 T2 | SRC-005..009, ING-001, ING-002 | `uv run --offline --frozen pytest -q tests/test_ingest_formats.py` | ❌ W0 | ⬜ pending |
| 35-07 T3 | all seven | `uv run --offline --frozen pytest -q tests/test_ingest_txt.py tests/test_ingest_vtt.py tests/test_chunking.py tests/test_meeting_layer.py && uv run --offline --frozen pytest -q && uv run --offline --frozen ruff check .` | ✅ | ⬜ pending |
| 35-08 T1-T2 | ING-002 (PRC-001) | PNG signature and size check on `.planning/phases/35-readers/ui-check/*.png` (see 35-08 `<verify>`) | ❌ W0 | ⬜ pending |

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
