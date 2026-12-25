# Phase 50 research — enrichment cache replay

## User Constraints

Use the existing recorded provider and the ticket's speaker/text boundary edit. [CITED: ticket 127, working brief]

<phase_requirements>

## Phase Requirements

[ENR-005 (Cache and limits)](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md#requirement-enr-005-cache-and-limits) governs this phase. The same spec defines ENR-003 (Extracted items) and ENR-004 (Item validation). [VERIFIED: openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md:43-71]

</phase_requirements>

## Summary

The cache write chooses `segment_work.filtered_key if segment_drops else key`. This treats every rejection as dependent on the meeting. The missing field in the ticket takes the branch `if type(first) is not int or type(last) is not int:` before transcript lookup. Changing a speaker boundary cannot supply that field in the recorded reply. [VERIFIED: src/mnv/enrich.py:419-435] [VERIFIED: src/mnv/enrich_items.py:74-86]

## Architectural Responsibility Map

| Responsibility | Existing owner | Planning implication |
| --- | --- | --- |
| Explain item rejection | Item validator | Convey whether a rejection can change with the transcript. Keep the user-facing reason. [VERIFIED: src/mnv/enrich_items.py:72-108] |
| Choose cache scope | Enrichment orchestration | Use the prompt key when every rejection is permanent. Keep the meeting key if any rejection depends on transcript evidence. [VERIFIED: src/mnv/enrich.py:241-263,429-435] |
| Estimate calls and validate hits | Meeting planner | Keep `return not drops and validated == note` and the shared planner used before the budget check. [VERIFIED: src/mnv/enrich.py:202-206,264-273,417-418] |

## Standard Stack and Architecture Patterns

Use the existing `EnrichCache`, recorded CLI provider, and read-only DuckDB inspection. The key builder already includes `[source, prompt, PROMPT_VERSION, SCHEMA_VERSION, schema, self.model]`. Cached reads check both schema and the caller's validation callback. [VERIFIED: src/mnv/enrich_cache.py:45-58] [VERIFIED: tests/test_enrich_cache.py:273-294,390-411]

## Common Pitfalls

- A missing person can become valid when another segment changes. Preserve the scenario that appends `" Mira attended.\n"` and asserts six calls and publication of the commitment. [VERIFIED: tests/test_enrich_cache.py:273-294]
- An old meeting-scoped entry contains the accepted items alone. Its reply does not identify why items were removed. Preserve existing lookup precedence and avoid promoting that entry solely because its surviving items validate. [VERIFIED: src/mnv/enrich.py:187-199,256-263,429-432]
- A comparison using only `read_notes(store)` omits the items table. Query the full set of published item IDs and text before and after replay and assert exactly one expected decision. [VERIFIED: tests/test_enrich_publication.py:30-35]

## Validation Architecture

Extend the offline cache tests using the existing boundary pair and the assertions `changed.utterances != segment.utterances` and `segment_prompt(updated, changed) == prompt`. Record the valid and malformed decisions in the same segment reply. Check initial and replay publication, the dry-run estimate, the zero-call budget, and the provider log. Capture the failing dry run before implementing the repair. [VERIFIED: tests/test_enrich_cache.py:390-431] [CITED: ticket 127, acceptance criteria]

Run the focused regression, then `uv run pytest tests/test_enrich*.py`, `uv run pytest`, and `uv run ruff check .`. [CITED: AGENTS.md, Commands] [CITED: ticket 127, Checks]

## Project Constraints (from AGENTS.md)

Keep tests offline with the deterministic embedder. Preserve existing assertions and use relative paths in tracked artifacts. Keep requirement text in OpenSpec and include the proposal, design and delta spec in the plan's canonical references. Use English for code comments. [CITED: AGENTS.md, Rules and Requirements]
