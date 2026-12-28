# Phase 82: Translate role, ingest and store mode - Context

**Gathered:** 2026-12-29
**Status:** Ready for planning.

<domain>
## Phase Boundary

Ticket 252 follows plan 82-04 (long translations). Read the ticket with lead comments 1 and 2 and the lead comment 8 and the working brief in comment 11.
</domain>

<decisions>
## Implementation Decisions

- For TRN-003 (English ingest) and TRN-007 (resumable translation), use comment 1 for `_write_store` and `TranslationSession.prepare`. Comments 8 and 10 resolve the voting population. Keep the question path separate under TRN-004 (question translation).
- For TRN-003 and TRN-001 (translate role), use comment 2 for the local adapter and its cache identity. Check the store digest shortcut separately from the cache lookup.

### Discussion decisions

Use ticket 252 (meeting language detection), lead comment 8, as the decision record for all four areas. The numbered points below refer to that comment.

- [auto] Benchmark — point 1 selects piece-based mixes. Use its two meeting sizes separately in the audit. TRN-002 (local translator choice) and BEN-007 (retrieval questions) cover separate measurements.
- [auto] Mixed scripts — point 2 selects script-specific letter counts for TRN-003 (English ingest) and design D4. Use the mixed Han and Latin example as a boundary check.
- [auto] Summary — point 3 selects exclusive categories for TRN-003 and D4. Keep TRN-001 (translate role) failure handling separate.
- [auto] Progress — point 4 selects completed translation candidates, including cache hits, and excludes the active group from the file count. Pair with comment 1 and TRN-007 (resumable translation).

For the old-store case, follow the ticket acceptance check and comment 10. Examine the digest shortcut under STO-002 (idempotent re-ingest) independently of the adapter cache. Use STO-001 (layer store) for the transaction boundary.

<canonical_refs>
## Canonical References

- `openspec/changes/translate-to-english/proposal.md`
- `openspec/changes/translate-to-english/design.md` (D2 and D4)
- `openspec/changes/translate-to-english/specs/translation/spec.md`
- `openspec/changes/translate-to-english/specs/benchmark/spec.md`
- `openspec/specs/store/spec.md` (STO-001 and STO-002)
- `docs/audit/translation.md` and `README.md`
- `.planning/phases/82-translate-role-ingest-and-store-mode/82-VERIFICATION.md`
</canonical_refs>

<code_context>
## Existing Code Insights

- `bench/translation_data.py` defines the language set. `bench/translation.py` measures individual languages.
- `src/mnv/translation.py` checks length before support and reports progress over pending rows. `tests/test_translation_ingest.py` checks Japanese and restart progress independently.
- `src/mnv/store.py` checks the digest before translation. `src/mnv/local_translation.py` supplies the adapter version to the cache key.
</code_context>

<specifics>
## Specific Ideas

Use the exact strings in lead comment 2 for the split checks.
</specifics>

<deferred>
## Deferred Ideas

None.
</deferred>
