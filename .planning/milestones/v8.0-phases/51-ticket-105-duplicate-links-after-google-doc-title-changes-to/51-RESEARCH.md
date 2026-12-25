# Phase 51 research · Google Doc retitles and duplicate detection

## User Constraints

Scope is ticket 105. The evidence below comes from source inspection and archived verification. The regression has not been run in this research step.

## Phase Requirements

[SRC-008](../../../openspec/specs/sources/spec.md) · [COL-004, COL-005, COL-006](../../../openspec/specs/collections/spec.md) · [STO-001](../../../openspec/specs/store/spec.md)

## Summary

Persist the provider's export decision during Drive sync and read it when the build selects a filename for date parsing. Sync already knows whether it exported a document. The build currently guesses from the title and cache suffix. A title ending in the cache suffix defeats this test. The archived P9 case records the failure. [VERIFIED: src/mnv/sources.py:455-486; src/mnv/routing.py:155-169; src/mnv/build.py:537-560; .planning/milestones/v7.0-phases/39.1-fix-duplicate-links-after-build-for-unreadable-kept-meetings/39.1-VERIFICATION.md:125-132]

## Architectural Responsibility Map

| Component | Responsibility and evidence |
| --- | --- |
| Drive sync | Supply export status from `item.mime_type == gdrive.DOC_MIME`. Save it in the existing per-file transaction, including the unchanged branch. [VERIFIED: src/mnv/sources.py:197-219,455-510] |
| SQLite manifest | Add an optional table keyed by stable file identity. Store an explicit true or false for synced Drive files. A missing row indicates unknown provenance. Existing schema creation runs on every normal open via `conn.executescript(SCHEMA)`. [VERIFIED: src/mnv/manifest.py:98-110] |
| Routing | Use the recorded flag when selecting the filename for fresh reads. Keep the existing suffix fallback when the provenance row is absent. [VERIFIED: src/mnv/routing.py:155-169,229-237] |
| Collection build | Read provenance alongside the manifest file rows. For known exports, omit the stored filename when checking an ambiguous display date. For known ordinary files, use the stored filename. Preserve the existing legacy branch. All three retained-member paths call the same helper. [VERIFIED: src/mnv/build.py:249-259,270-278,294-314,353-362,487-501,530-561] |

## Standard Stack

Use the existing Python SQLite driver, DuckDB, and pytest. The project pins `"duckdb==2.0.1"` and locks pytest at `version = "9.2.0"`. No additional package is needed for this approach. [VERIFIED: pyproject.toml:6-10; uv.lock:1713-1715]

## Architecture Patterns

Write the provider flag and file row in the same transaction. A sync failure must leave any previously recorded flag consistent with retained content. Join the evidence with a left join so older records still reach the current code. Add the optional table to the existing schema creation script. Existing tests assert `row.keys()[-1] == "source_path"` and `migrated[0] == 2`. They use a subset check for table names. [VERIFIED: tests/test_manifest.py:154-178; src/mnv/manifest.py:98-110; src/mnv/sources.py:197-219,474-493]

## Don't Hand-Roll

Use the existing date parser, `reader_date`, and duplicate detector, `find_links`. A display date can come from `meeting_id_date(meeting_id)` even if the reader found no date. Keep display formatting, similarity thresholds, primary selection and embedding writes outside the fix. [VERIFIED: src/mnv/ingest.py:773-796; src/mnv/layers.py:181-186; src/mnv/build.py:294-315,537-561]

## Common Pitfalls

- A filename ending in a different suffix before the rename can belong to an ordinary file. Existing tests cover `[".srt", ".md"]` renamed to text. Inferring the old file type from that suffix would break these cases. [VERIFIED: tests/test_duplicates.py:1269-1276,1303-1327]
- Existing rows may have no evidence until the next successful Drive sync. Leave their current behavior intact. The already-renamed ambiguous case cannot always be reconstructed from old suffixes alone. A successful unchanged sync provides the missing observation without rewriting the store. [VERIFIED: src/mnv/sources.py:197-219,455-468; tests/test_duplicates.py:963-979]
- An unreadable cache records a build error. Verify the retained rows and links even when the command reports that error. [VERIFIED: src/mnv/routing.py:233-248; src/mnv/build.py:269-276,299-315]

## Code Examples

For a known export use the existing expression `reader_date(header, None if doc_export else source_file, None)`. Set the export decision from persisted evidence and keep the existing lazy created-time handling. [VERIFIED: src/mnv/build.py:544-560]

## Validation Architecture

| Check | Offline validation |
| --- | --- |
| Public sync and build | Use the fake Drive fixture. Create a dated-title Doc with no creation time and a second file with similar but different words and a real matching filename date. Build, rename the Doc to a text title, sync identical bytes, then build. Assert both link maps explicitly and compare review pairs. An exact-text pair would bypass the date-dependent branch. [VERIFIED: tests/test_gdrive.py:108-118,872-891; tests/test_duplicates.py:921-937; openspec/specs/collections/spec.md:56-72] |
| Unreadable after rename | Repeat the final build after removing the exported cache copy. Check the read error, retained utterances, duplicate targets, and review list. Also test a Doc header date that conflicts with its title, so preserving the result by discarding all Doc dates fails. [VERIFIED: src/mnv/build.py:487-501,544-560; src/mnv/routing.py:233-248] |
| Older stores | Exercise a populated pre-change manifest without the optional table. Verify missing evidence uses historical behavior, then sync unchanged bytes to populate provenance and repeat against the same DuckDB file. Preserve ordinary text filename dating and prior suffix-rename coverage. [VERIFIED: src/mnv/manifest.py:98-110; tests/test_duplicates.py:963-990,1269-1276] |
| Focused and full gates | Run the new test cases first, then `uv run pytest tests/test_gdrive.py tests/test_duplicates.py tests/test_manifest.py`, `uv run pytest`, and `uv run ruff check .`. The existing fake Drive fixture and hash embedder support offline tests. [VERIFIED: tests/test_gdrive.py:108-118; tests/test_duplicates.py:908-911; AGENTS.md:7-16] |

## Security Domain

Use parameter-bound queries for the new read and write. Keep schema names fixed. Existing file records and retained-date queries bind their data using `?`. [VERIFIED: src/mnv/sources.py:199-217; src/mnv/build.py:517-526]

## Project Constraints (from AGENTS.md)

Keep the core offline, preserve the pinned model setup, use the test embedder, and retain all existing tests. Follow ticket scope. Use relative paths and English code comments and PR text. Apply the PR media rule if a visible page changes. Consume OpenSpec as the requirement authority, cite IDs in GSD artifacts, and restrict implementation to the GSD workflow. [VERIFIED: AGENTS.md:7-29]

## Confidence

High for the failure mechanism and integration points, based on source inspection and the recorded P9 result. The optional manifest table is a proposed implementation. The phase tests must establish its behavior on both fresh and older stores.
