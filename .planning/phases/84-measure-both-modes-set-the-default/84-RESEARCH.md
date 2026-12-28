# Phase 84 — Research

## User Constraints

Ticket 209, comments 3 and 6. Consult the active proposal, design, both delta specs and archived audit design before planning. [VERIFIED: ticket 209]

## Project Constraints (from AGENTS.md)

Use GSD for implementation. Cite OpenSpec IDs. Schedule the ticket's canonical corrections for execution. Use English, relative paths, offline tests for every change, and existing test coverage. Use `uv run pytest` and `uv run ruff check .`. Apply PR media rules if a page changes. [VERIFIED: AGENTS.md:5-25, ticket 209]

## Summary

Trace the configuration through store preflight, translation preparation and evaluation. Treat measurement as an independent consumer of the resulting search path. [VERIFIED: src/mnv/config.py:1244-1250, src/mnv/retrieval_eval.py:163-221]

## Architectural Responsibility Map

| Concern | Primary | Secondary | Evidence |
|---|---|---|---|
| Mode resolution | Store metadata | Configuration | [VERIFIED: src/mnv/store.py:102-112] |
| Translation | Local adapter | Group preparation | [VERIFIED: src/mnv/translation.py:234-284] |
| Scoring | Evaluation | Search | [VERIFIED: src/mnv/retrieval_eval.py:207-221] |
| Comparison | Benchmark | CI | [VERIFIED: bench/compare.py:16-56] |

## Phase Requirements

TRN-006. Related references TRN-005, TRN-007, TRN-004, BEN-001, BEN-007, D2, D5 and archived D4. [VERIFIED: .planning/REQUIREMENTS.md:10-10, ticket 209]

## Standard Stack

Reuse the existing Python project and test runner. No dependency additions proposed. [VERIFIED: pyproject.toml:6-6,56-62]

## Architecture Patterns

Configuration → store preflight → effective per-store context → preparation → persistence. The parser currently uses `language_mode=settings["language"].get("mode", "multilingual")`. Preserve the distinction between omitted and explicit settings when constructing or replacing configuration. [VERIFIED: src/mnv/config.py:1248-1248]

Use the result of `check_mode` for existing stores. It already handles `stored = row[0] if row else "multilingual"` and `if mode is not None and stored != mode:`. Ingest needs consistent checks across its reader and transaction. [VERIFIED: src/mnv/store.py:102-112,551-560]

Build currently discards the result of `check_mode(conn, mode, "mnv build")` and calls `create_store_schema(conn, identity, remote_role, config.language_mode)`. Carry each store's resolution into its plan. Inspect both preparation and persistence paths. [VERIFIED: src/mnv/build.py:212-220,249-253,838-845]

Evaluation → search → question preparation → per-store query. Retrieval passes only the embed role at its search call. The question helper substitutes `RoleConfig("local")` when configuration is absent. Answer scoring already passes configuration to the answer layer. Test the actual query at the embedding boundary across all three commands. [VERIFIED: src/mnv/retrieval_eval.py:207-216, src/mnv/translation.py:125-134, src/mnv/answer_eval.py:20-21, src/mnv/find.py:474-479]

## Don't Hand-Roll

Use `questions` to reject duplicate identifiers and check set equality before pairing. Reuse `bootstrap` directly for each group. It uses `np.random.default_rng(0)`, `np.empty(10_000)` and `np.percentile(samples, [2.5, 97.5])`. Check the sign using an asymmetric example. [VERIFIED: bench/compare.py:16-56]

## Common Pitfalls

The runtime probe catches import errors before model loading. Separate these boundaries. Count pending utterances before deduplication by cache path. Inspect failure bookkeeping and retries on unchanged files. [VERIFIED: src/mnv/local_translation.py:26-35,55-64, src/mnv/translation.py:234-284]

Avoid deriving grouped statistics from rounded display values. Join raw row metrics to the original gold metadata by identifier. [VERIFIED: src/mnv/retrieval_eval.py:206-225, bench/compare.py:16-37]

## Code Examples

The search path uses `question = prepare_question(config, query, [conn for _, conn in conns])` and `search_text = question.text if english else query`. Exercise this path rather than translating independently in evaluation. [VERIFIED: src/mnv/find.py:474-479]

## Runtime State Inventory

Stored data uses `store_info` and `language.mode`. Preserve metadata without a migration. [VERIFIED: src/mnv/store.py:102-112]
No changes proposed to service configuration, OS registrations, secrets or installed artifacts. Those external surfaces are outside worker scope. [VERIFIED: ticket 209]

## Environment Availability

Shell probes returned Python 3.15.2, uv 0.13.8 and OpenSpec 1.16.0. Leave cached weight checks to the manual execution task. [VERIFIED: python3 --version, uv --version, openspec --version, ticket 209]

## Validation Architecture

Use offline pytest with focused selectors for TRN-005 and TRN-006. Add new coverage for the evaluation path and paired metrics. Include the benchmark tests explicitly when running locally. The default setting is `testpaths = ["tests"]` and CI supplies `PYTEST_ADDOPTS: tests bench -k '${{ matrix.shard }}'`. [VERIFIED: pyproject.toml:56-59, .github/workflows/ci.yml:34-56]

Keep manual measurements separate from automated tests. Check the gold row counts before comparing reports. [VERIFIED: ticket 209, wc -l tests/eval/bench/retrieval-gold*.jsonl]

## Security Domain

Input validation and disclosure controls apply. Reuse existing metadata validation and diagnostic redaction. Report only the provider label. Avoid logging configurations or sensitive inputs. [VERIFIED: src/mnv/store.py:102-112, src/mnv/retrieval_eval.py:188-221, ticket 209]

## Sources and confidence

High confidence in current code paths from direct source inspection. No runtime results claimed. No open decisions. [VERIFIED: ticket 209, sources above]
