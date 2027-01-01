# Phase 102 — Rebuild integration notes

Requirement text: STO-005 and STO-002 (modified) in openspec/changes/one-store/specs/store/spec.md, design D5.

## What the code has

- `staged_store(path, fresh=True)` in src/mnv/build.py publishes a new, checkpointed file with one rename and clears interrupted writes. `store_locks` takes the locks of a build. Removal (phase 101) uses both. Rebuild uses them without a change.
- `insert_meeting` in src/mnv/store.py makes windows, segments, vectors and keyword terms from a `Transcript`. The stored utterances hold every field of a `Transcript`, and `meetings` holds its title, date and header lines.
- `Translations.prepare` in src/mnv/translation.py applies the language rules, the cache and the error texts of ingest and build.
- Windows depend on texts, speakers and the `layers` settings. Segment boundaries depend on window vectors, so they follow the embedder.
- `segment_notes` and `items` refer to segments by ID. `mnv enrich` also puts the segment title in the window header.

## Older formats

- Format 2 has had the same tables since it was introduced. Later releases added `language.mode`, the two English columns, the note tables, `items`, `active_sources` and `removed_meetings`. All are optional in an older store.
- Format 1 has utterances with text, speaker and start time. It has no header lines, end times, source lines or windows. A rebuild from it would lose header lines for good, although the source file has them. STO-001 says to delete and rebuild such a store, so `mnv rebuild` refuses it with that advice.

## Rules from other requirements

- RNK-003: with no embedder configured, every command on an existing store uses the recorded embedder. So does a rebuild, with the exception in STO-005 No embedder configured.
- TRN-005: with no explicit mode, every command uses the mode of the store. So does a rebuild.
