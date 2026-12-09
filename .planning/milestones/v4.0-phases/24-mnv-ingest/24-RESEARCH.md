# Phase 24 research — mnv ingest

Research date 2026-12-09. Confidence is high for the repository interfaces and the probed DuckDB operations. The transaction and CLI scenarios below are proposed verification work for implementation.

## User Constraints

Ticket #47 covers `STO-001, STO-002`. Include the ingest entry point for the existing embedding scenarios. Phase 25 owns semantic search. [VERIFIED: .planning/ROADMAP.md:130-154] [CITED: openspec/changes/add-layered-embeddings/specs/embeddings/spec.md]

<canonical_refs>
- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md
</canonical_refs>

## Summary

Add a local store module and a thin CLI handler. Reuse the completed layer builder, which ends with `return items, segments, meeting`. Decouple embedder selection from construction so ingest can inspect an existing store and skip unchanged transcripts before opening a model. Today construction calls `snapshot_download(` directly. [VERIFIED: src/mnv/layers.py:156-173] [VERIFIED: src/mnv/embeddings.py:48-67,77-85]

## Architectural Responsibility Map

| Owner | Implementation work |
|---|---|
| CLI | Register ingest alongside the existing subcommands, dispatch before the index fallback, validate explicit embedder choices, and print buffered results after commit. [VERIFIED: src/mnv/cli.py:33-79] |
| Embeddings | Expose selection metadata without construction. Preserve the current option/environment/default precedence and the existing `get_embedder` interface including `local_files_only`. [VERIFIED: src/mnv/embeddings.py:77-85] |
| Ingest and layers | Use the directory collector, existing text parsers and three-layer builder. [VERIFIED: src/mnv/index.py:40-43] [VERIFIED: src/mnv/ingest.py:31-52,83-97,122-133] [VERIFIED: src/mnv/layers.py:156-173] |
| DuckDB store | Own schema, backend identity check, digest comparison and transaction. Use OpenSpec as the column-by-column contract. [CITED: openspec/changes/add-layered-embeddings/specs/store/spec.md#scenario-store-tables] |

## Project Constraints (from AGENTS.md)

- Use `uv sync`, `uv run pytest` and `uv run ruff check .`. Cover each change with tests and retain existing assertions. Keep the pinned local model, offline hash tests, opt-in model marker and absence of keys or paid services. [VERIFIED: AGENTS.md:7-14]
- Limit changes to the ticket. Put extras in a separate ticket. Use English in PRs and comments. Include a screenshot or interaction video for page-changing PRs. [VERIFIED: AGENTS.md:15-17]
- Keep requirement text solely in OpenSpec. GSD reads the canonical specs and implements the change. At milestone creation use existing IDs and linked titles without an interview. Include proposal, design and delta spec references when planning. Archive the change after the milestone PR merges. [VERIFIED: AGENTS.md:19-24]

## Standard Stack and Environment Availability

Use the existing project dependencies `"duckdb==2.0.1"`, `"model2vec==0.12.1"`, and `"numpy>=2.4.6"`. The lockfile pins pytest to `version = "9.2.0"`. No new package is proposed. The local offline uv cache supplied DuckDB 2.0.1 for a Python 3.11 transaction probe. [VERIFIED: pyproject.toml:5-12] [VERIFIED: uv.lock:792-793] [VERIFIED: local offline DuckDB probe]

## Architecture Patterns

1. Discover inputs. The directory helper uses `sorted(paths, key=lambda p: p.name)`. Use the same suffix policy for a single file. Use the filename stem as the meeting ID. [VERIFIED: src/mnv/index.py:29-43,155-163]
2. Look up the selected backend's class metadata before construction. For each file hash the raw bytes. Decode the same snapshot with `utf-8-sig` and call the appropriate existing parser only when the digest differs. This keeps the digest and records tied to the same input. [VERIFIED: src/mnv/ingest.py:31-52,122-133] [CITED: openspec/changes/add-layered-embeddings/design.md#d8-idempotence]
3. For an existing database, compare metadata, delete affected rows by meeting ID and insert their replacements under one explicit transaction for the entire invocation. Skip the layer builder and row writes on a digest match. For a new database, stage privately in the destination directory and publish only a successfully committed and closed file, protecting an existing destination against replacement by a competing creator. Buffer output until the database is saved. [CITED: openspec/changes/add-layered-embeddings/specs/store/spec.md]

## Don't Hand-Roll

Reuse `build_meeting_layers`, the directory collector, existing parsers and backend names. Bind the records as SQL values. Convert the vector to a Python list for binding and declare the destination column with the fixed dimension. [VERIFIED: src/mnv/layers.py:156-173] [VERIFIED: src/mnv/index.py:40-43] [VERIFIED: src/mnv/embeddings.py:25-30,40-50] [VERIFIED: local offline DuckDB probe]

## Code Examples

The storage integration can consume existing builder output directly. [VERIFIED: src/mnv/layers.py:156-173]

```python
utterances, segments, meeting = build_meeting_layers(path.stem, transcript, backend)
```

In the in-memory DuckDB probe, inserting a Python list into a fixed float array, deleting its row and reinserting the same primary key succeeded. Rolling back restored the original vector. Use explicit transaction control and bound parameters for the store tests. [VERIFIED: local offline DuckDB 2.0.1 probe]

## Common Pitfalls

- Calling `get_embedder` to discover a name loads the model. Set a loader trap in the mismatch test and assert that neither construction nor fallback occurred. [VERIFIED: src/mnv/embeddings.py:48-67,77-85]
- Per-file commits can pass the happy-path tests and still leave a partial folder import. Exercise a valid changed transcript sorted before an invalid one and compare every table before and after. Repeat against a fresh destination. [CITED: openspec/changes/add-layered-embeddings/specs/store/spec.md#requirement-sto-001-layer-store-and-mnv-ingest]
- Removing a line renumbers later utterances, so an ID can legitimately recur. Compare the replaced meeting to an independent fresh build of its edited file. Compare the other meetings to the original snapshot. [VERIFIED: src/mnv/layers.py:87-107] [CITED: openspec/changes/add-layered-embeddings/specs/store/spec.md#scenario-a-changed-transcript]

## Validation Architecture

<phase_requirements>

| ID and canonical scenarios | Planned offline checks |
|---|---|
| [STO-001](../../../openspec/changes/add-layered-embeddings/specs/store/spec.md#requirement-sto-001-layer-store-and-mnv-ingest) | Inspect all table and column names, metadata values and fixed vector types after reopening. Check the sorted sample output, cardinalities, cross-meeting links, single-file fixture, custom and default destinations, top-level-only discovery, and byte-identical BM25 file. Parameterize each specified bad input against new and existing stores. Add the mixed-batch rollback check above. |
| [STO-002](../../../openspec/changes/add-layered-embeddings/specs/store/spec.md#requirement-sto-002-re-ingest-is-idempotent) | Snapshot full sorted rows including vectors, check repeat output and guard against rebuilding on a digest hit. Compare a one-meeting replacement to fresh output. Force an explicit conflicting backend, assert its exact diagnostic content, exit code, untouched rows and zero loader calls. |
| [EMB-001 ingest integration](../../../openspec/changes/add-layered-embeddings/specs/embeddings/spec.md#scenario-an-unknown-embedder) | Drive argument parsing through the command. Cover unknown option value, environment-only selection, explicit override, and the default with the environment cleared and the loader intercepted. |
| [EMB-002 ingest integration](../../../openspec/changes/add-layered-embeddings/specs/embeddings/spec.md#scenario-the-model-cannot-be-loaded) | Run the command in a fresh subprocess with isolated cache variables and offline mode. Check return code, one model-naming stderr line, and absence of the new store. Existing backend test supplies an environment setup that also overrides inherited cache locations. [VERIFIED: tests/test_embeddings.py:132-145] |

</phase_requirements>

Add the focused tests in the implementation wave. Suggested quick command after adding them: `uv run pytest tests/test_store.py tests/test_cli_ingest.py`. Phase gate: `uv run pytest` and `uv run ruff check .`. The existing autouse fixture sets `MNV_EMBEDDER` and `HF_HUB_OFFLINE` for ordinary tests, and the project default is `addopts = "-m 'not model'"`. [VERIFIED: tests/conftest.py:4-8] [VERIFIED: pyproject.toml:31-34]

## Security Domain

Apply input validation and data-integrity controls at the local CLI and database boundary. Use bound values for paths, transcript fields and identifiers stored as data. Keep table names and vector dimensions under application control. Test one-line diagnostics without leaking transcript contents. Authentication, sessions and access-control changes are outside this CLI ticket. [CITED: openspec/changes/add-layered-embeddings/proposal.md#non-goals] [VERIFIED: src/mnv/index.py:137-144]
