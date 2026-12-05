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

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Gate: ING-002 `.vtt` reader present on the branch (D-01), otherwise the execute step reports `blocked`
- [ ] `tests/test_index.py`, `tests/test_cli_index.py`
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
