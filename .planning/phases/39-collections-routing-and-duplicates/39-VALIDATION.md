---
phase: "39"
slug: "collections-routing-and-duplicates"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-14"
---

# Phase 39 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (>=8, dev group), `addopts = "-m 'not model'"` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/<file>.py -x -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~130 seconds (baseline 1833 passed in 127.81 s) |

---

## Sampling Rate

- **After every task commit:** Run the task's own test file (quick run command)
- **After every plan wave:** Run `uv run pytest && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds per task, 130 seconds per wave

---

## Per-Task Verification Map

Filled by the planner from the plans; requirement-to-test mapping is in 39-RESEARCH.md "Validation Architecture".

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 39-xx-xx | xx | x | COL-00x | — | see plans | unit/CLI | see plans | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Shared test helpers: synthetic 500+ word meeting generator, replace-every-kth-word helper, folder-source config writer, fake classify command
- [ ] New test files: `tests/test_routing.py`, `tests/test_collections_config.py`, `tests/test_duplicates.py`, `tests/test_build.py`, `tests/test_cli_route_review.py`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `mnv route --dry-run` leaves manifest and stores unchanged | COL-001, COL-003 | Also automated; the ticket asks for a manual check too | Run `mnv sync`, `mnv build`, then hash `.mnv/manifest.sqlite` and `index/*/layers.duckdb`, run `mnv route --dry-run`, compare hashes |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 130s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
