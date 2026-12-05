---
phase: "2"
slug: "read-txt-transcripts-ticket-2-ing-001"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options] testpaths = ["tests"]`) |
| **Quick run command** | `uv run pytest tests/test_ingest_txt.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~2 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_ingest_txt.py -q`
- **After every plan wave:** Run `uv run pytest && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

Filled in by the planner from `02-RESEARCH.md` § Validation Architecture (Phase Requirements -> Test Map).

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 2-01-01 | 01 | 1 | ING-001 | T-02-03 | Files decoded as `utf-8-sig`; decoding errors propagate | integration (real files in `data/`) — tracer | `uv run pytest tests/test_ingest_txt.py::test_weekly_sync_scenario tests/test_ingest_txt.py::test_marco_line_gives_62_seconds tests/test_ingest_txt.py::test_data_dir_returns_utterances -q` | ❌ W0 (created by this task) | ⬜ pending |
| 2-01-02 | 01 | 1 | ING-001 | T-02-01 | Non-matching lines skipped without raising; linear-time `UTTERANCE_RE` (2,000-char line < 1.0 s) | unit (sample transcript) | `uv run pytest tests/test_ingest_txt.py -q` (10 named line-rule tests; node IDs in 02-01-PLAN.md Task 2 verify) | ✅ after 2-01-01 | ⬜ pending |
| 2-01-03 | 01 | 1 | ING-001 | T-02-02, T-02-03 | Only direct `.txt` regular files read, no recursion; invalid UTF-8 raises | unit (`tmp_path`) + full suite | `uv run pytest -q` (3 named tests; node IDs in 02-01-PLAN.md Task 3 verify) | ✅ after 2-01-01 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_ingest_txt.py` — tests for ING-001 (all rows of the research test map); created by task 2-01-01 (tracer), extended by 2-01-02 and 2-01-03
- No framework install and no `conftest.py` needed.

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
