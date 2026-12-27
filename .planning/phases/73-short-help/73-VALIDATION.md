---
phase: 73
slug: short-help
status: complete
nyquist_compliant: false
wave_0_complete: true
created: "2026-12-27"
---

# Phase 73 — Validation strategy

Use pytest from pyproject.toml. Task 1 creates tests/test_cli_help.py. Run the focused tests after each task and the full offline suite after the wave. Use the configured 600-second test gate.

| Task | Reference | Automated check | Status |
|---|---|---|---|
| 73-01-01 | ONB-004 Help | `uv run --offline pytest -q tests/test_cli_help.py -k short_help` | Passed |
| 73-01-02 | ONB-004 Hidden commands still work, ONB-003, T-73-01, T-73-02 | `uv run --offline pytest -q tests/test_cli_help.py` | Passed |
| 73-01-03 | ONB-004, T-73-SC | `uv run --offline mnv --help` and `uv run --offline mnv help --all` | Passed |

Review both README examples against the installed CLI. Record each hidden command's exit status and repeat the registry check after integration. Run `uv run --offline pytest`, `uv run --offline ruff check .` and `openspec validate --all --strict` before verification.

See the [verification report](73-VERIFICATION.md) for results and the [terminal review](73-UI-REVIEW.md) for both help views.
