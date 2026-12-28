---
phase: "91"
slug: "ticket-210-close-milestone-v12-0-and-archive-both-changes"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-29"
---

# Phase 91 — Validation Strategy

## Test Infrastructure

| Property | Value |
|---|---|
| Framework | pytest, Ruff, OpenSpec and repository benchmarks |
| Config file | pyproject.toml |
| Quick run command | `uv run --offline --locked pytest tests/test_no_local_paths.py` |
| Full suite command | `uv run --offline --locked pytest` |
| Estimated runtime | Measure during execution, including the separate scale run |

## Sampling Rate

Run the quick check after each task commit. Run the full suite and the final checks below after maintenance and before verification. Allow time for the full suite to finish. Phase 89 recorded 619 seconds for tests and benchmarks.

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---|---|---|---|---|---|---|---|---|---|
| 91-01-01 | 01 | 1 | All 17 IDs | T-91-01 | Confirm merged evidence | Audit | `git merge-base --is-ancestor 20a095c HEAD` | Yes | Pending |
| 91-01-02 | 01 | 1 | All 17 IDs | T-91-01 | Check preserved records | Archive | `git ls-tree -r 20a095c .planning/phases` compared with archive | Yes | Pending |
| 91-01-03 | 01 | 1 | TRN-008, SEM-005, MCP-008, MCP-009, STO-001 | T-91-01 | Check both archives | Specification | `openspec validate --all --strict` | Yes | Pending |
| 91-01-03 | 01 | 1 | All 17 IDs | T-91-SC | Check unchanged behavior | Regression | `uv run --offline --locked pytest` and `uv run --offline --locked ruff check .` | Yes | Pending |
| 91-01-03 | 01 | 1 | TRN-006, BEN-007 | T-91-02 | Check recorded inputs | Replay | `uv run --offline --locked python bench/language_modes.py replay` | Yes | Pending |
| 91-01-03 | 01 | 1 | QLT-001, QLT-002 | T-91-02 | Check scale report | Benchmark | `uv run --offline --locked python bench/scale.py measure --meetings 1000 --seed 42 --out scale-1000.json` then `uv run --offline --locked python bench/scale.py check --baseline docs/audit/scale.json --current scale-1000.json` | Yes | Pending |

## Wave 0 Requirements

Existing infrastructure covers all checks. Use offline mode and the hash embedder.

## Manual-Only Verifications

Review the eleven evidence links, the four specification edits and the order of the maintenance commits. Automated checks alone cannot establish semantic equivalence or provenance.

## Validation Sign-Off

- [ ] Verify each task and its evidence.
- [ ] Confirm all checks passed without changing baselines.
- [ ] Record the final validation status.

**Approval:** Pending
