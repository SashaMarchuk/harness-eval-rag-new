---
phase: "37"
slug: "wire-readers-into-sync-and-add"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-14"
---

# Phase 37 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ≥ 8 (uv-managed), `addopts = "-m 'not model'"` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run --offline --frozen pytest -q tests/test_cli_sync.py tests/test_cli_add.py tests/test_gdrive.py tests/test_sources_config.py` |
| **Full suite command** | `uv run --offline --frozen pytest -q && uv run --offline --frozen ruff check .` |
| **Estimated runtime** | ~2 seconds quick, ~110 seconds full |

---

## Sampling Rate

- **After every task commit:** Run the quick run command
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

Filled in by the planner from the PLAN.md tasks. Requirement → test map (from 37-RESEARCH.md § Validation Architecture):

| Requirement | Behaviour | Test Type | Automated Command | File Exists | Status |
|-------------|-----------|-----------|-------------------|-------------|--------|
| SRC-005 | Source `format` reaches the reader | integration | `uv run --offline --frozen pytest -q tests/test_cli_sync.py -k format` | ❌ W0 | ⬜ pending |
| SRC-005 | `mnv add --format` chooses the reader | integration | `uv run --offline --frozen pytest -q tests/test_cli_add.py -k format` | ❌ W0 | ⬜ pending |
| SRC-005 | No format: SRC-005 order per fixture | integration | `uv run --offline --frozen pytest -q tests/test_cli_sync.py -k fixture` | ❌ W0 | ⬜ pending |
| SRC-005 | Unknown reader name rejected (source and `--format`) | integration | `uv run --offline --frozen pytest -q tests/test_cli_sync.py tests/test_cli_add.py tests/test_sources_config.py -k format` | ❌ W0 | ⬜ pending |
| SRC-009 | `parsed` summary line on sync (folder, Drive) and add | integration | `uv run --offline --frozen pytest -q tests/test_cli_sync.py tests/test_gdrive.py tests/test_cli_add.py` | ❌ W0 | ⬜ pending |
| SRC-009 | Zero-utterance file is an error (sync new key, sync existing key, add) | integration | `uv run --offline --frozen pytest -q tests/test_cli_sync.py tests/test_cli_add.py -k "empty or suffix_edges"` | ❌ W0 | ⬜ pending |
| SRC-004 | Upload key, id and refusals unchanged | regression | `uv run --offline --frozen pytest -q tests/test_cli_add.py` | ✅ | ⬜ pending |
| D-08 | STATE.md has no `blocked by #76` | doc check | `grep -c 'blocked by #76' .planning/STATE.md` (expect 0) | n/a | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] New tests listed as ❌ above, written in the same plan as the code they cover (no stubs; fixtures copied from `tests/fixtures/formats/`).
- Existing infrastructure covers the framework: no new conftest or fixture file is needed.

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
