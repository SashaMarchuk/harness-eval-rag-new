# Phase 82: Translate role, ingest and store mode - Context

**Gathered:** 2026-12-29
**Status:** Blocked pending lead decisions on ticket 252 (meeting language detection).

<domain>
## Phase Boundary

Ticket 252 follows plan 82-04 (long translations). Read the ticket with lead comments 1 and 2 and the working brief in comment 5.
</domain>

<decisions>
## Implementation Decisions

- For TRN-003 (English ingest) and TRN-007 (resumable translation), use comment 1 for `_write_store` and `TranslationSession.prepare`. Comment 5 resolves the voting population. Keep the question path separate under TRN-004 (question translation).
- For TRN-003 and TRN-001 (translate role), use comment 2 for the local adapter and its cache identity. Check the store digest shortcut separately from the cache lookup.

### Open decisions

1. Which language combinations and ratios define the detection benchmark? TRN-002 (local translator choice) covers model comparison. BEN-007 (questions in other languages) covers retrieval. Neither defines a detection mix. Ticket 252 lists synthetic cases separately. Specify whether ratios use sentences or pieces.
2. Which scripts qualify for the length exception? TRN-003 and design D4 (language detection) give no mixed-script rule. For an unspaced string with two Han letters and four Latin letters, which letters count?
3. Which summary counters include short English and short unsupported utterances? TRN-003 covers translator calls. D4 covers unsupported counts. The ticket adds a short count without defining overlap. TRN-001 covers bad replies separately.
4. Does progress count every classified utterance or only translation candidates? TRN-007 and lead comment 1 use “utterances” while the existing counter uses pending work. Does the file count include the active group before storage?
</decisions>

<canonical_refs>
## Canonical References

- `openspec/changes/translate-to-english/proposal.md`
- `openspec/changes/translate-to-english/design.md` (D2 and D4)
- `openspec/changes/translate-to-english/specs/translation/spec.md`
- `openspec/changes/translate-to-english/specs/benchmark/spec.md`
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
