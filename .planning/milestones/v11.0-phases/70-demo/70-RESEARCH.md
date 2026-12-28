# Phase 70: Demo research

## User Constraints

Ticket 165 (bundled demo), group 1. See the onboarding delta and design D1, D3 and D4.

## Project Constraints (from AGENTS.md)

Use GSD, English comments, offline tests and Ruff. Preserve existing tests and OpenSpec. Keep local paths and credentials out of tracked files. Limit edits to this ticket.

## Summary

Use the existing local search paths. Check every model load, including store reopen.

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Dispatch | CLI | Demo module | Isolate config handling |
| Search | Local backend | Temporary storage | Reuse ranking |

<phase_requirements>

| ID | Title | Research support |
|---|---|---|
| ONB-001 | Demo | Packaging, dispatch and model loading below |

</phase_requirements>

## Standard Stack

[VERIFIED: pyproject.toml:5-15] Existing stack includes `requires-python = ">=3.11"` and `"model2vec==0.12.1"`. Use the project lockfile.

## Architecture Patterns

- [VERIFIED: pyproject.toml:41-42] Wheel root `packages = ["src/mnv"]`. Inspect the built wheel for resources.
- [VERIFIED: src/mnv/index.py:29-43] `TRANSCRIPT_SUFFIXES = {".txt", ".vtt"}`. Place samples together at the top level of the input folder.
- [VERIFIED: src/mnv/cli.py:407-413] Dispatch follows `config = load_config(args.config)`. Route the demo before that call.

## Don't Hand-Roll

[VERIFIED: src/mnv/find.py:409-454] Reuse `find` and its `bm25_scores` and `backend.embed_query` flow. Use `hit.title` [VERIFIED: src/mnv/cli.py:685-697] for display.

## Common Pitfalls

- [VERIFIED: src/mnv/embeddings.py:58-76] The constructor defaults to `local_files_only: bool = False`. Check the flag at the actual snapshot boundary.
- [VERIFIED: src/mnv/store.py:242-252] Store loading uses `return get_embedder(alias)`. A preflight alone leaves subsequent loads exposed.
- [VERIFIED: src/mnv/search.py:124-131] The keyword formatter uses `hit.meeting_id`. Resolve the title from index metadata.

## Environment Availability

Local version probes returned Python 3.15.2, uv 0.13.8 and OpenSpec 1.16.0. Use the project environment for execution.

## Validation Architecture

Run `uv run --offline pytest tests/test_demo.py` per task and `uv run --offline pytest` at the phase gate. Map ONB-001 to isolated CLI, model boundary and wheel checks in the new test module. Use the operator cache instructions for manual verification.

## Security Domain

Apply input validation at the parser and test the error path. Use fixed package resources and scoped temporary storage. No authentication, session or cryptographic changes.

## Assumptions Log

None.
