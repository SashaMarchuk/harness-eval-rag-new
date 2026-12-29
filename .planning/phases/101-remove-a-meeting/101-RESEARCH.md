# Phase 101 — Removal integration notes

## User Constraints

Use ticket 275 comments 4 and 8 as the decision record. Read the one-store proposal, design D4 and delta specs at the current branch tip. The earlier implementation references below are relative to commit 726eb62 (previous removal implementation).

<phase_requirements>
## Phase Requirements

| ID | Research support |
|---|---|
| STO-004 | Store, manifest and cache boundaries below |
| IDX-001 | Legacy file boundary only |
</phase_requirements>

## Project Constraints (from AGENTS.md)

Keep requirement text in OpenSpec. Use GSD, offline tests, English comments and repository-relative references. Keep all compatible tests. See AGENTS.md for review and media gates.

## Architectural Responsibility Map

| Layer | Integration point | Evidence |
|---|---|---|
| CLI | Trace both input paths before resolving readers. | [VERIFIED: 726eb62 src/mnv/cli.py:734-755,873-874] `from mnv.store import ingest`, `lines = add_file(config, args.file, source=args.source, format=args.format)` |
| Storage | Reuse the catalog copy, parameterized filters and duplicate update. | [VERIFIED: 726eb62 src/mnv/remove.py:68-102,228-231] `with staged_store(target.path, fresh=True) as conn:` |
| Manifest | Preserve the shared-ID migration and checkpoint sequence. | [VERIFIED: 726eb62 src/mnv/manifest.py:403-445] `_allow_shared_ids(conn)`, `conn.execute("VACUUM")` |

## Architecture Patterns

Inspect live rows → resolve target sets → preview or locked writes → reopen for independent checks. Keep the scope calculation independent of prior outcomes. Use the same catalog for preview and execution. For interruptions, trace the last durable source identity across each write before choosing the order of swaps.

- [VERIFIED: 726eb62 src/mnv/removal_ids.py:7-23,47-51] Reuse `source_key`, `path_key` and `id_key`. Track whether a write can clear a local block through `remember`.
- [VERIFIED: 726eb62 src/mnv/build.py:315-324,391] Compare the build identity set with the folder ingest path. Build uses `Translations(config, config.index_dir / ".translations")`.
- [VERIFIED: 726eb62 src/mnv/store.py:733-762] Trace the direct-store identity mapping alongside collection membership. Ingest uses `Translations(config, store_dir / ".translations", replay, record)`.
- [VERIFIED: 726eb62 src/mnv/sources.py:113-148] Check the exact output of `cache_name` against the prefix search in `erase_source_cache`. Test a prefix lookalike and shared paths.
- [VERIFIED: 726eb62 src/mnv/remove_cache.py:63-96] Review `cache.retain_live(live, _valid_reply, originals=originals)` and the callers of that cache API together.

## Common Pitfalls

Use the prior findings and both validator reports as regression inputs. Check the root store alongside collection stores, and exercise reused stems and named restores against the current decision record. Verify the legacy file in isolation from keyword command behavior. Baseline from counting the two prior modules with wc -l is 232 + 96 = 328 lines.

## Runtime State Inventory

Inspect persisted DuckDB tables, SQLite rows and journals, derived caches and legacy index artifacts in disposable fixtures. No service, OS registration, credential, environment or installed package migration is planned.

## Security Domain

Apply input validation at the filesystem boundary. Test path containment, links, nonregular entries, malformed JSON and SQL parameter binding. Review local write authorization through existing locks. Authentication, sessions and new cryptographic primitives are outside this phase.

## Validation Architecture

[VERIFIED: pyproject.toml:44-57] Existing development constraints include `hypothesis>=6.179.0` and `pytest>=8`. Use the existing lockfile and hash fixtures. No installation task.

| ID | Test surface | Suggested command |
|---|---|---|
| STO-004 | Existing removal fixtures | `nice -n 10 uv run --offline --no-sync pytest -q tests/test_remove*.py` |
| STO-004 | New state machine | `time nice -n 10 uv run --offline --no-sync pytest -q tests/test_remove_stateful.py` |
| IDX-001 | Legacy file fixtures | `nice -n 10 uv run --offline --no-sync pytest -q tests/test_remove_cache.py` |

Run focused checks per task and the full offline suite at the phase gate. Collect write boundaries deterministically before randomized sequences. Use independent snapshots for the oracle.
