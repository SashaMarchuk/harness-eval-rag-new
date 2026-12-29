---
phase: 96
slug: webvtt-sub-second-times
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 96 validation

## Test framework

- Focused: `nice -n 10 uv run --offline pytest tests/test_cli_show.py tests/test_cli_ingest.py tests/test_ingest*.py tests/test_reader*.py`
- Full: `nice -n 10 uv run --offline pytest`
- Lint: `nice -n 10 uv run --offline ruff check .`
- Specification: `nice -n 10 openspec validate --all --strict`

## Per-task verification

| Source | Target | Check |
|---|---|---|
| SRC-011 scenario 1 | tests/test_cli_show.py | Fixture, direct parse and literal CLI output |
| SRC-011 scenario 2 | tests/test_cli_show.py | Parameterized parse and ordered database query |
| Ticket 201 comment 5 | docs/audit/readers.md | Compare generator output and check saved bytes |
| Ticket 201 comment 5 | README.md | Review citation paragraph and configuration diff |

## Sampling

Run focused checks after adding the cases. Run all gates before completion. Use the pinned readers command in the audit document with `--check`, then compare against the commit recorded before execution with `git diff --exit-code "$starting_commit" -- bench/results/readers tests/fixtures/exports`.

## Planning checks

Shell syntax passed with `sh -n -c` for each command in 96-01-PLAN.md. Execution is pending.

- Pass `nice -n 10 uv run --offline pytest tests/test_cli_show.py::test_src_011_teams`
- Pass `nice -n 10 uv run --offline pytest tests/test_cli_show.py tests/test_cli_ingest.py tests/test_ingest*.py tests/test_reader*.py`
- Pass `nice -n 10 uv run --offline --with webvtt-py==0.5.1 --with pysrt==1.1.2 --with srt==3.5.3 python bench/readers.py --check`
- Pass `nice -n 10 uv run --offline python bench/readers_report.py | diff -u docs/audit/readers.md -`
- Pass `nice -n 10 uv run --offline pytest`
- Pass `nice -n 10 uv run --offline ruff check .`
- Pass `nice -n 10 openspec validate --all --strict`

## Wave 0

- [ ] Add both regression cases to the existing CLI test harness.

## Sign-off

- [ ] Both scenarios pass.
- [ ] Audit and documentation checks pass.
- [ ] Full suite, lint and strict validation pass.
