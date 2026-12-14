---
phase: "41"
slug: "close-milestone-v7-0-ticket-111"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-15"
---

# Phase 41 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. The check IDs and the check script are in [41-RESEARCH.md](41-RESEARCH.md#validation-architecture).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (via `uv run`), ruff, openspec CLI 1.16.0 |
| **Config file** | `pyproject.toml` |
| **Quick run command** | `uv run pytest -q tests/test_no_local_paths.py tests/test_eval.py tests/test_config_docs.py` |
| **Full suite command** | `uv run ruff check . && uv run pytest -q` |
| **Estimated runtime** | ~180 seconds |

---

## Sampling Rate

- **After every task commit:** Run the quick run command and the check IDs the task owns
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite and the whole check script must be green
- **Max feedback latency:** 180 seconds

---

## Per-Task Verification Map

Filled by the planner per task, using the check IDs 1a–9 of 41-RESEARCH.md. "Script IDs" means: the verify extracts the research check script into a temp file, guards that it is complete, runs it and counts the FAIL lines of those IDs (must be 0).

| Task ID | Plan | Wave | Ticket AC | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-----------|------------|-----------------|-----------|-------------------|-------------|--------|
| 41-01-01 | 01 | 1 | AC1 | T-41-01, T-41-03 | Only `openspec archive` writes requirement text; milestone 8 untouched | script | Script IDs 1a, 1b, 1c, 1d, 8 | ✅ | ⬜ pending |
| 41-01-02 | 01 | 1 | AC2 | T-41-02 | IDs and titles only, no requirement text | script | Script IDs 2d, 2b REQUIREMENTS, 3c requirements-left | ✅ | ⬜ pending |
| 41-01-03 | 01 | 1 | AC2 (phase archive) | T-41-04 | Moves are pure renames | git + script | R100 rename gate; script ID 2e | ✅ | ⬜ pending |
| 41-02-01 | 02 | 2 | AC2 | T-41-05, T-41-06 | Phase-to-PR map from git history; no guessed PR number | script + link check | Script IDs 2b MILESTONE-AUDIT, 2c; link check on the audit | ✅ | ⬜ pending |
| 41-02-02 | 02 | 2 | AC2 | T-41-06, T-41-07 | Links rewritten to `../../` depth | script + link check | Script ID 2b ROADMAP; link check on v7.0-ROADMAP.md | ✅ | ⬜ pending |
| 41-03-01 | 03 | 3 | AC2 | T-41-08 | No requirement text | script + link check | Script ID 2a; link check on MILESTONES.md, RETROSPECTIVE.md | ✅ | ⬜ pending |
| 41-03-02 | 03 | 3 | AC3 (PROJECT part) | T-41-09, T-41-10 | No next milestone started | script + link check | Script IDs 3c project-current, 3c project-link; link check on PROJECT.md | ✅ | ⬜ pending |
| 41-04-01 | 04 | 4 | AC3 | T-41-11, T-41-12 | Phase 41 details archived before the live section goes | script + link + JSON check | Script IDs 3a, 3b, 6; link check on ROADMAP.md, STATE.md; state.json check | ✅ | ⬜ pending |
| 41-04-02 | 04 | 4 | AC4 (+ AC1, AC2 re-check) | T-41-13, T-41-14 | No product code changed; no absolute path in tracked files | full suite + script | `uv run ruff check .`; `uv run pytest -q`; whole script; `uv run pytest -q tests/test_no_local_paths.py` | ✅ | ⬜ pending |
| 41-04-03 | 04 | 4 | Scope item 2 (phase archive) | T-41-11 | GSD still resolves phase 41 | gsd-tools + script | `find-phase 41 --pick directory`; folder presence; whole script from the archived RESEARCH; `tests/test_no_local_paths.py` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements.

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 180s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
