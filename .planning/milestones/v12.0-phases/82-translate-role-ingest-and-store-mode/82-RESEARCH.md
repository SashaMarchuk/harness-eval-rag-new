# Translation ingest integration

<canonical_refs>
@openspec/changes/translate-to-english/proposal.md
@openspec/changes/translate-to-english/design.md
@openspec/changes/translate-to-english/specs/translation/spec.md
@openspec/changes/translate-to-english/specs/benchmark/spec.md
@openspec/changes/translate-to-english/tasks.md
@openspec/specs/providers/spec.md
@openspec/specs/eval/spec.md
@openspec/specs/onboarding/spec.md
@openspec/specs/store/spec.md
</canonical_refs>

The audit and src/mnv/local_translation.py supply the pin. The benchmark has its own runtime. Keep it isolated.

The role_chat replay context currently takes a Boolean recording flag. Preserve evaluation callers. Share keying and redaction with ingest. Protect replay from provider setup and cache hits.

The store writer stages new databases and skips unchanged digests. Keep completed translations outside staging. Track failures separately from source identity. The collection writer has its own staging path.

Layer construction feeds both vectors and term rows. Keep original text available for display and keyword indexing. Check the store_info metadata path before opening model resources. Preserve legacy schemas.

The README loader test treats the planned translator row specially. Replace that exception with normal parity coverage. Submit dependency changes for human review.

Read the canonical references in order. Use group 3 and design D1, D2 and D4. Read ticket 207 (translation ingest) decisions in comments 3 and 4 and the audit. Use synthetic inputs, the hash embedder and recorded replies or fakes. Block network calls, including downloads. Leave the benchmark, question translation, general result expansion and default switch to their assigned groups.

Acquire the run's stage:planning slot for shared planning writes and release it before tests. Review diffs for secrets and local paths before staging. Revert only this plan's commits for rollback. Use disposable stores for tests.
