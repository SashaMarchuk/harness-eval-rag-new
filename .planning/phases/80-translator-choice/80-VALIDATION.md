---
phase: 80
slug: translator-choice
status: draft
nyquist_compliant: true
wave_0_complete: false
---

# Phase 80 validation

Use the repository pytest setup. Run each focused check after its task. Keep the planning slot released. Use the recorded replay cases for every test. Run the full suite at the end of wave 2.

| Task | Wave | Requirement | Type | Automated command | File exists | Status |
|---|---|---|---|---|---|---|
| 80-01-01 | 1 | TRN-002 | replay | `uv run --offline pytest tests/test_translation_bench.py -k replay_run` | Wave 1 | Pending |
| 80-01-02 | 1 | TRN-002 | integrity | `uv run --offline pytest tests/test_translation_bench.py -k inputs` | Wave 1 | Pending |
| 80-01-03 | 1 | TRN-002 | worker | `uv run --offline pytest tests/test_translation_bench.py` | Wave 1 | Pending |
| 80-02-01 | 2 | TRN-002 | selection | `uv run --offline pytest tests/test_translation_choice.py tests/test_config_docs.py` | Wave 2 | Pending |
| 80-02-02 | 2 | TRN-002 | counts | `uv run --offline pytest tests/test_translation_choice.py` | Wave 2 | Pending |
| 80-02-03 | 2 | TRN-002 | committed evidence | `uv run --offline pytest tests/test_translation_choice.py` | Wave 2 | Pending |

## Wave 0

Each plan creates its first test before implementation. The existing pytest runner needs no extra setup.

## Execution checks

Run the benchmark and winner repeat outside pytest as specified in plan 02. Record both commands and the comparison in the audit. Run `uv run --offline pytest`, `uv run --offline ruff check .` and `openspec validate --all --strict`. Check the baseline diff for manifest changes and unintended files.

## Sign-off

Pending execution. Record the result of each command in the corresponding summary.
