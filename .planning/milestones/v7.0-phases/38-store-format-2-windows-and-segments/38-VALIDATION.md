---
phase: "38"
slug: "store-format-2-windows-and-segments"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-14"
---

# Phase 38 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Derived from 38-RESEARCH.md "Validation Architecture".

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >= 8 (dev group); marker `model` deselected by default (`pyproject.toml`) |
| **Config file** | `pyproject.toml` |
| **Quick run command** | `uv run pytest -q tests/test_layers.py tests/test_store.py tests/test_config.py -x` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~120 seconds (baseline 1714 passed, ~111 s) |

---

## Sampling Rate

- **After every task commit:** the quick command for the touched module, plus `uv run ruff check .`
- **After every plan wave:** `uv run pytest`
- **Before `/gsd-verify-work`:** `uv run pytest`, `uv run pytest -m model` (cached weights only) and `uv run ruff check .` green; `mnv eval` measured on a scratch store outside the repo for the PR
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

Filled by the planner per task (`<automated>` verify blocks). Requirement → test map: 38-RESEARCH.md "Phase Requirements → Test Map".

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| (per plan) | | | | | | | | | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/fixtures/topics.txt` — LAY-006 Three topics (recipe in 38-RESEARCH.md)
- [ ] Synthetic Ukrainian meeting fixture under `tests/fixtures/` — SEM-002
- [ ] New test modules for windows, terms, source lines and old-store refusal
- No framework install needed.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `mnv eval` numbers reported in the PR | EVAL-001 (ticket #98) | Numbers go into the PR text | `uv run mnv ingest data --embedder hash --store <scratch>` then `uv run mnv eval --store <scratch>`; same with `model2vec` from cached weights |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
