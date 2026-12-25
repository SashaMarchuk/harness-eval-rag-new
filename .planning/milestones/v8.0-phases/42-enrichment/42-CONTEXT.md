# Phase 42 — Enrichment

Ready for planning · 2026-12-20

<domain>

Ticket 114 covers task group 1 of `add-enrichment-and-access` (ENR-001 through ENR-005). Its fixture scope is in `tasks.md`, group 1.

</domain>

<decisions>

[SashaMarchuk’s recorded answer in ticket 114, comment 5](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/114#issuecomment-7872771761) covers all three decisions.

1. **Publication after a segment fails** [ENR-001 Enrich command](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md#requirement-enr-001-enrich-command), [ENR-002 Segment and meeting results](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md#requirement-enr-002-segment-and-meeting-results), [ENR-004 Item validation](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md#requirement-enr-004-item-validation), [CFG-006 JSON replies](../../../openspec/specs/providers/spec.md#requirement-cfg-006-json-replies), [COL-006 Collection stores](../../../openspec/specs/collections/spec.md#requirement-col-006-collection-stores).
2. **Admission, retries and exit status** [ENR-001 Enrich command](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md#requirement-enr-001-enrich-command), [ENR-005 Cache and limits](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md#requirement-enr-005-cache-and-limits), [CFG-004 OpenAI-compatible provider](../../../openspec/specs/providers/spec.md#requirement-cfg-004-openai-compatible-provider), [CFG-006 JSON replies](../../../openspec/specs/providers/spec.md#requirement-cfg-006-json-replies).
3. **Command model identity** [ENR-005 Cache and limits](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md#requirement-enr-005-cache-and-limits), [CFG-007 Command provider](../../../openspec/specs/providers/spec.md#requirement-cfg-007-command-provider).

</decisions>

<canonical_refs>
- openspec/changes/add-enrichment-and-access/proposal.md
- openspec/changes/add-enrichment-and-access/design.md
- openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md
- openspec/changes/add-enrichment-and-access/tasks.md
- openspec/specs/providers/spec.md
- openspec/specs/collections/spec.md
</canonical_refs>

<code_context>

`src/mnv/build.py` publishes collection stores via `os.replace`. `src/mnv/config.py` holds the configured command arguments, and `src/mnv/command_provider.py` expands placeholders for individual invocations.

</code_context>
