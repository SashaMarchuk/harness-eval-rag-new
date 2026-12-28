---
phase: 72-error-contract
plan: "02"
requirements-completed: [ONB-003]
---

# Phase 72 plan 02

Ticket 225 (CLI diagnostic collisions) continued ticket 167 (command errors) after ticket 184 (milestone opening). The local merge e7a318a integrated 917e865 (third corrective handoff). The planning slot protected both shared updates. The branch kept the Markdown work and both phase plans.

Commit cb49092 (diagnostic fields and regression tests) removed the fallback in the CLI. It keeps templates and fields together through exceptions and batches. The CLI cleans fields before rendering. The trace formatter handles each frame path and name separately. Early debug errors resolve credential references without constructing providers. The original phase evidence remains available for independent review.

## Execution evidence

- The pre-fix default and debug calls to `uv run --offline mnv index missing` with synthetic `TEST_KEY=Check` returned 1 and lost the missing-folder explanation. All four new cases failed initially. After the fix, `uv run --offline pytest -q tests/test_cli_errors.py -k index_collision` passed all four. Direct calls with and without `--debug` matched every line for both folder names. Only the matching folder field became `<redacted>`.
- The first focused run exposed obsolete whole-message expectations. The first full run exposed four stale upload assertions after integration and four subprocess failures during a configuration refactor. The refactor now returns the diagnostic names to the loader. The upload tests now check the full repair. The focused and full reruns passed.
- `uv run --offline pytest -q tests/test_cli_errors.py -k 'index_collision or trace_fields or diagnostic_fields or provider_message_collision or trace_header_collision'` passed 29 checks. These include repeated values, escaped text, control characters, URLs and frame fields.
- `uv run --offline pytest -q tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_every_registered_command_has_an_error_case` passed 57 checks. All 28 approved rows matched in both modes. The inventory covered 24 commands.
- `uv run --offline pytest -q tests/test_cli_errors.py tests/test_cli_config.py tests/test_cli_batches.py tests/test_cli_help.py tests/test_cli_route_review.py tests/test_cli_serve.py tests/test_cli_sync.py tests/test_enrich_cli.py tests/test_build.py tests/test_config.py tests/test_mcp_config.py tests/test_openai_provider.py` passed 449 tests.
- `uv run --offline pytest -q` passed 2,887 tests with one expected failure and five model tests deselected.
- `uv run --offline ruff check .` passed. `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed 25 items.
- Byte comparisons against 917e865 (third corrective handoff) matched the approved table and all 11 original phase files, including both screenshots. The independent failure record remains in the run folder.
- `git diff --exit-code 92f812c HEAD -- openspec/` confirmed the starting specifications, including SRC-012 (Markdown opt-in). `git diff --check 92f812c HEAD` passed.

The change covers the CLI and its error producers. The additional files beyond the plan list carry diagnostic fields through the command, provider and batch paths. The tests also cover upload and ingest assertions from the integrated tree. The branch is ready for code review.
