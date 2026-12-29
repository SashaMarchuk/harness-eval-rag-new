# Phase 99 research

## User constraints

Use 99-CONTEXT.md decisions D-01 through D-06 and its canonical references. See AGENTS.md for project constraints and ticket 230 comment 5 for reporting.

## Architecture

- Extract the operation inside `_run_ingest` before printing. Reuse the configuration, warnings and skip handling in both command adapters. [VERIFIED: src/mnv/cli.py:722-748]
- Compare the call in `_run_find` with `_search_results`. The latter explicitly constructs `Filters(types=("utterance",))`. Reuse find defaults and preserve collection and language metadata. [VERIFIED: src/mnv/cli.py:985-1002, src/mnv/api.py:175-204]
- Trace both HTML handlers through the API helpers. Keep meeting name checks, escaping and error handling when pruning the file branch. [VERIFIED: src/mnv/web.py:200-222, src/mnv/api.py:261-275]
- In `_keyword_hits`, replace the disk builder with in-memory scoring. Keep shared tokenization and display functions. Check imports in find, windows, terms, embeddings, sources and gdrive. [VERIFIED: src/mnv/demo.py:12-34, src/mnv/search.py:14-42]

## Runtime state inventory

Inspect stored data through existing store readers. Leave old files in place. No service configuration, OS registration, secret changes or package rebuilds planned. Scope covers repository code only. Use the existing stack in pyproject.toml.

## Validation architecture

Use isolated temporary directories and the deterministic test embedder. Compare ordered pairs from actual command output with API responses. Check logical rows for repeatability instead of comparing database file bytes. Retain error and rollback coverage. [VERIFIED: AGENTS.md:7-17, tests/test_cli_index.py:31-156]

| Reference | Focused test command |
|---|---|
| IDX-001, ONB-002 | `nice -n 10 uv run pytest tests/test_cli_index.py tests/test_doctor.py` |
| SRCH-001, SRCH-002 | `nice -n 10 uv run pytest tests/test_cli_search.py tests/test_search.py` |
| API-001, API-002, WEB-001 through WEB-003 | `nice -n 10 uv run pytest tests/test_api.py tests/test_api_meeting.py tests/test_web.py tests/test_web_meeting.py` |
| ONB-001 | `nice -n 10 uv run pytest tests/test_demo.py` |

Run the full offline suite, Ruff, strict OpenSpec validation and tracked-path checks at the phase gate. Route PRC-001 evidence to the UI and shipping steps.
