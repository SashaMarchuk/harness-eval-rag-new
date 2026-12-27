---
phase: 77
slug: ticket-214-macos-access-control-test-maintenance
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-27"
---

# Phase 77 — Validation strategy

Use pytest with pyproject.toml on macOS. Run the focused test after the edit and the full suite after the wave. See the plan for the isolated negative probe and evidence capture.

## Per-Task Verification Map

| Task | Check | Command | Status |
|---|---|---|---|
| 77-01-01 | Enrichment publication | `uv run --offline pytest -q tests/test_enrich_publication.py::test_enrich_preserves_named_darwin_acl` | pending |
| 77-01-02 | Repetition and negative probe | Run the focused command in the plan loop and isolated fixture | pending |
| 77-01-03 | Offline suite | `UV_OFFLINE=1 HF_HUB_OFFLINE=1 PYTEST_ADDOPTS="tests bench" uv run pytest` | pending |
| 77-01-03 | Lint and specs | `uv run --offline ruff check .` and `openspec validate --all --strict` | pending |

Existing fixtures cover the setup. Review the failure location and restoration evidence before verification.
