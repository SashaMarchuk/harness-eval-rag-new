# Phase 42 discussion for ticket 114

Status: blocked pending owner decisions. The ticket thread through comment 3 adds no decisions on these cases.

<canonical_refs>
- openspec/changes/add-enrichment-and-access/proposal.md
- openspec/changes/add-enrichment-and-access/design.md
- openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md
- openspec/changes/add-enrichment-and-access/tasks.md
- openspec/specs/providers/spec.md
- openspec/specs/collections/spec.md
</canonical_refs>

1. **Publication after one segment fails.** ENR-002 (“Too long”) and CFG-006 settle the validation retry and segment failure. ENR-001 settles continuation after a meeting failure. COL-006 governs replacement of the store file. None chooses the contents of that file for a meeting with two successful segments and one failed segment. The owner decision is whether to retain the previous published meeting or publish the successful segments, and whether a summary of only those segments may be shown.
2. **Cache hits, retries and budget exhaustion.** For admission, ENR-001 and ENR-005 count planned provider work. A known cache hit contributes zero calls and zero input tokens of its own. If a meeting summary still needs a call, its estimate includes all segments, including those whose replies came from cache. CFG-004 (“Rate limited”) and CFG-006 (“An invalid reply is retried once”) distinguish logical calls from individual requests. They settle retry behavior, but do not say whether extra requests and their tokens reduce the budget available to subsequent meetings. ENR-005 (“A call limit” versus “A usage limit”) gives a provider-limit exit status but leaves the configured-cap exit status open. The owner decisions concern retry accounting and whether reaching a configured cap with work remaining signals success or failure to scripts.
3. **Model changes behind a command.** CFG-004 supplies an explicit model for OpenAI. CFG-007 and the command fields in src/mnv/config.py expose argv and execution options. ENR-005 needs model identity, and neither the command contract nor the ticket identifies a signal for a wrapper switching models behind unchanged argv. The owner decision is whether changing argv is the operator's cache-invalidation mechanism or an independent model/version identifier is needed.
