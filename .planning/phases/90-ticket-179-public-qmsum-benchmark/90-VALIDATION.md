---
phase: "90"
slug: ticket-179-public-qmsum-benchmark
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-28"
---

# Phase 90 — Validation Strategy

## Test Infrastructure

Use pytest via pyproject.toml. Run `uv run --offline pytest tests/test_qmsum.py` after each task and `uv run --offline pytest` after each wave and before verification. Time the first run to establish feedback latency.

## Per-Task Verification Map

| Task ID | Requirement | Check | Method | Status |
|---|---|---|---|---|
| 90-01-01 | QLT-003 | Mapping and checksum mismatch | Synthetic CLI and gold reader | pending |
| 90-01-02 | QLT-003 | Scope, aggregation and baseline | Offline integration and audit validation | pending |
| 90-01-03 | QLT-003 | Weekly gate | Boundary tests and workflow review | pending |

## Wave 0 Requirements

Create tests/test_qmsum.py and synthetic fixtures in the first task. Use existing pytest infrastructure.

## Manual-Only Verifications

Run the public benchmark once per embedder during execution. Check the audit record against both runs. Inspect the first available hosted timing under the lead's decision in 90-CONTEXT.md.

## Validation Sign-Off

- [ ] Automated checks and manual evidence reviewed
- [ ] Sampling continuity confirmed
- [ ] Feedback latency measured
- [ ] Validation status updated

**Approval:** pending
