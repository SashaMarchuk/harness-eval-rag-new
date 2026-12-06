---
phase: "8"
slug: "bm25-index-and-mnv-index-command-ticket-5-idx-001"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 (dev group) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/test_index.py tests/test_cli_index.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run the quick run command plus `uv run ruff check .`
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

Filled by the planner from `08-RESEARCH.md` § Validation Architecture (requirement → test map). Every ticket check maps to a named test there:
index exists and every transcript represented; two builds byte-identical; hash-seed independent; shuffled listing order; hand-computed df / lengths / avgdl; rebuild over existing equals fresh; counts printed; IDX-001 scenario on `data/` (needs the ING-002 reader, D-01).

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 8-01-01 | 01 | 1 | IDX-001 (D-01 gate) | — | Reader absent: report blocked, write nothing | gate | `grep -cE '^def [A-Za-z_]*vtt[A-Za-z_]*\(' src/mnv/ingest.py` | ✅ | ⬜ pending |
| 8-01-02 | 01 | 1 | IDX-001, checks 1-2 | T-8-01, T-8-02 | JSON only; tests write under tmp_path | integration | `uv run pytest tests/test_cli_index.py -k sample_data` | ❌ W0 | ⬜ pending |
| 8-02-01 | 02 | 2 | IDX-001, checks 2, 6 (D-02, D-08) | — | N/A | unit | `uv run pytest tests/test_index.py` | ❌ W0 | ⬜ pending |
| 8-02-02 | 02 | 2 | IDX-001, checks 3-5 (D-03, D-07) | T-8-04 | Bytes independent of hash seed and listing order | unit + subprocess | `uv run pytest tests/test_cli_index.py tests/test_index.py -k "byte_identical or hashseed or rebuild or listing_order or ordered_by_name"` | ❌ W0 | ⬜ pending |
| 8-03-01 | 03 | 3 | IDX-001, discretion errors (D-07) | T-8-06, T-8-07, T-8-08 | Clean errors, existing index intact, no transcript text in messages | CLI + unit | `uv run pytest tests/test_cli_index.py tests/test_index.py -k "clear_error or duplicate_meeting_id or usage_error or keeps_existing or atomic"` | ❌ W0 | ⬜ pending |
| 8-03-02 | 03 | 3 | IDX-001, check 1 via console (D-09) | T-8-09 | One scripts entry, no dependency, uv.lock unchanged | e2e subprocess | `uv run pytest tests/test_console_script.py` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Gate: ING-002 `.vtt` reader present on the branch (D-01), otherwise the execute step reports `blocked`
- [ ] `tests/test_index.py`, `tests/test_cli_index.py`, `tests/test_console_script.py`
- [ ] No framework install needed

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `pyproject.toml` `[project.scripts]` edit approved | D-09 | `pyproject.toml` is on `autonomy.always_human_paths` | A person reviews the one-line entry at ship |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
