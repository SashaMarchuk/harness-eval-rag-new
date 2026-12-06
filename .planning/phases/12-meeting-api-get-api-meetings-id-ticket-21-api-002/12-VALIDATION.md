---
phase: "12"
slug: "meeting-api-get-api-meetings-id-ticket-21-api-002"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 12 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Source: 12-RESEARCH.md "## Validation Architecture". Requirement text: API-002 in openspec/changes/add-web-ui/specs/api/spec.md.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (locked in uv.lock), `testpaths = ["tests"]` |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.ruff]`) |
| **Quick run command** | `uv run pytest tests/test_api_meeting.py tests/test_index.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_api_meeting.py tests/test_index.py -q` and `uv run ruff check .`
- **After every plan wave:** Run `uv run pytest && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite green, ruff clean, `uv sync --locked` green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

Filled by the planner per task. Ticket checks that must each map to a test:

Commands use pytest node ids: `-k known` would also select `unknown`, and `-k title` would also select the known-meeting test.

| Check | Plan / Task | Requirement | Test Type | Automated Command | File Exists | Status |
|-------|-------------|-------------|-----------|-------------------|-------------|--------|
| Dependency list pinned after install | 12-01 / T2 | API-002 | unit | `uv run pytest tests/test_console_script.py::test_entry_point_declared -q` | ✅ (edit) | ⬜ pending |
| Ticket check 1: known meeting → 200, correct title, every utterance (speaker, start, text) | 12-02 / T1 (tracer) | API-002 | integration | `uv run pytest tests/test_api_meeting.py::test_known_meeting_returns_title_and_every_utterance -q` | ❌ W0 | ⬜ pending |
| Index rows carry `title` + `utterances` in reader order (D-07, D-08) | 12-02 / T1 | API-002 | unit | `uv run pytest tests/test_index.py::test_meeting_rows_carry_title_and_utterances_in_reader_order -q` | ✅ (edit) | ⬜ pending |
| Deterministic bytes with the new fields (D-10) | 12-02 / T1 | IDX-001 | integration | `uv run pytest tests/test_index.py tests/test_cli_index.py -q` | ✅ | ⬜ pending |
| Ticket check 2: order matches transcript line/cue order, not sorted by time (D-02) | 12-02 / T2 | API-002 | integration | `uv run pytest tests/test_api_meeting.py::test_utterances_keep_transcript_order_not_time_order -q` | ❌ W0 | ⬜ pending |
| Ticket check 3: unknown id → 404 (`no-such-meeting`) | 12-02 / T2 | API-002 | integration | `uv run pytest tests/test_api_meeting.py::test_no_such_meeting_returns_404 -q` | ❌ W0 | ⬜ pending |
| Ticket check 4: meeting with no utterances → 200 + `[]` (D-04) | 12-02 / T2 | API-002 | integration | `uv run pytest tests/test_api_meeting.py::test_meeting_without_utterances_returns_empty_list -q` | ❌ W0 | ⬜ pending |
| No title → meeting id as title (D-09) | 12-02 / T2 | API-002 | integration | `uv run pytest tests/test_api_meeting.py::test_missing_title_falls_back_to_meeting_id -q` | ❌ W0 | ⬜ pending |
| Missing, old or damaged index → fixed 503 | 12-02 / T3 | API-002 | integration | `uv run pytest tests/test_api_meeting.py::test_index_unavailable_returns_503 -q` | ❌ W0 | ⬜ pending |
| Ticket check 5: existing suite + linter pass | 12-01 / T2, 12-02 / T1-T3 | all | full suite | `uv run pytest -q` then `uv run ruff check .` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_api_meeting.py` — API-002 tests (new file)
- [ ] Update `tests/test_index.py:74-77, 85, 90` and `tests/test_console_script.py:23` to the new exact values (no weakening)
- [ ] `uv add fastapi`, `uv add --dev httpx2` (network; packages flagged by the legitimacy check — human-verify first)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Approve installing fastapi / httpx2 | — | Legitimacy check flagged them SUS (too-new release, no download data) | Confirm package names and versions before `uv add` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
