---
phase: 72-error-contract
plan: "03"
requirements-completed: [ONB-003, CFG-003]
---

# Phase 72 plan 03

Ticket 227 (Drive sync) continues ticket 225 (CLI corrections) after ticket 184 (milestone opening). The execution commit is `332f9af` (CLI repairs and restored history). The run used the worker branch with GSD branching disabled.

## Integration

The current checkout and `496eba1` (Markdown integration) had identical code, tests and README. I restored the phase changes from `4949881` (read-only handoff) and retained the new plan. All 18 historical files, including both screenshots, matched their original bytes. The approved table matched `917e865` (approved rows) and the handoff by Python syntax tree. The Markdown parser, tests and README matched the integrated handoff. OpenSpec matched the starting branch and `f22d9a5` (approved Markdown specification).

## Drive and masking

The pre-fix probe blocked the Google auth import. Four control runs passed. Both `gdrive` runs lost the explanation and installation command. After the repair, both printed

```text
mnv: error: source team: needs the gdrive extra (uv sync --extra gdrive). Check the source settings and access.
```

Both exited 1 with empty stdout. Debug added the handling point and traceback. Configuration rejects a source name that matches a credential. The tests exercise that rejection and inject a matching name after validation to check the sync boundary separately. The download probe uses an external message with repeated synthetic values and checks both streams.

Drive setup failures carry fixed templates. Download reasons remain variable. The CLI retains nested diagnostics through batch lists, provider wrappers and reader errors. The changes also cover configuration labels, store metadata, MCP startup and trace fields.

## Exception inventory

The Python syntax tree scan found 396 explicit raises with expressions. The collision matrix uses real dispatch or injects exceptions at the CLI boundary. It checks 293 cases in each mode. The original table, batch tests and reader and provider fixtures cover additional paths. No short-value masking remarks or variable leaks appeared.

| Producers | CLI handling |
| --- | --- |
| cli, config, admin_cli, catalog, catalog_keys | Parser usage and configuration errors, catalog checks and command-specific repairs |
| gdrive, sources, upload, manifest | Source errors, file status and batch messages, upload and manifest failures |
| docx_text, ingest, markdown, layers | Reader failures through parse_error_reason, upload and sync. Store layer construction replaces empty input errors with a store diagnostic. |
| index, search, store, find, show, semantic, build, enrich, enrich_store, routing, review | Dispatch, meeting and collection errors, build and enrichment batches, route decisions |
| embeddings, openai_embeddings, providers, command_provider, role_chat, provider_json | Model and provider wrappers, first-line extraction, replay, structured replies and command failures |
| eval, retrieval_eval, summary_eval | Evaluation and comparison errors with configuration labels |
| mcp_config, mcp_server | Client configuration and server startup. The mutually exclusive options fail in the parser. |
| api, mcp_describe, mcp_fetch, mcp_query, mcp_query_safety, mcp_search | HTTP and tool responses outside CLI error reporting |
| command_cleanup, read_budget, enrich_items, role_contracts | Internal timeout, rejection and validation paths. Provider and reader adapters translate errors before dispatch. |
| Built-ins and chains | OS, SQLite and DuckDB details remain variable. Debug prints frame locations and exception kinds. Parser exits and internal handling-point exceptions have separate checks. |

## Execution checks

- `uv run --offline pytest -q tests/test_cli_errors.py -k fixed_diagnostic` reproduced two failures before repair. The final Drive selection passed 28 checks.
- The original table, command inventory, index and route collisions, batch tests, readers, provider messages, trace fields, control characters and missing-extra selection passed 134 cases.
- The combined prior CLI, configuration, provider, console, build, Drive and Markdown selections passed 1,659 cases. The final CLI error, batch and Drive selection passed 806 cases.
- `uv run --offline ruff check .` and `uv run ruff check .` passed. `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed 25 items.
- `git diff --check 623e95c HEAD` passed against the planning commit. The tracked path test passed twice after the implementation commit.
- `env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -q` passed 3,539 tests in 433.24 seconds. Five model tests were deselected and one test failed as expected.
