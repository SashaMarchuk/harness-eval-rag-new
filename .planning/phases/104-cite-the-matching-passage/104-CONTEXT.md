# Phase 104: Cite the matching passage - Context

<domain>
## Phase Boundary

Group 6 of one-store, after phase 99 (shared store). Ticket 265 covers the citation change and its evidence.
</domain>

<decisions>
## Implementation Decisions

### Citation measurement

[auto] SEM-006 (matching passage citations), BEN-001 (synthetic benchmark) and EVAL-003 (retrieval metrics). Ticket 265, comment 5 settles both questions.

- Which window counts? Use the first stored window in window order for the relevant meeting. Ignore search rank and cutoff. Count each question once.
- Which overlap counts? Require every position from `first` through `last` inclusive. Exclude and report questions without a qualifying window.
- Score both choices on that same window. Check the first position against the passage for the baseline. For the new score use the maximum query dot product with stored utterance vectors, earliest position on ties.
- Use a fixed-input script in bench/, a hash test for the rule and one opt-in cached default run. Record the actual store and measurement in docs/audit/ranking.md. Explain any baseline discrepancy.
- The lead's original-text potion-base-8M run covered 240/240 questions with 0.333 baseline and 0.750 nearest. The earlier D7 trial is historical. Use the SEM-006 Measured scenario for acceptance.

### Integration

- Follow D7 and SEM-003 (hybrid ranking) for selection timing. Use transcript position for page links to distinguish repeated or missing times.
- Ticket 265, comment 3 settles bilingual display. Reuse the original and English fields for the cited utterance. Update the README example.
- Comments 2 and 3 settle PRC-001 (UI evidence) timing. Verify the page before review. Commit the screenshot during UI review and attach it at shipping.
</decisions>

<canonical_refs>
## Canonical References

- openspec/changes/one-store/proposal.md
- openspec/changes/one-store/design.md (D7)
- openspec/changes/one-store/tasks.md (group 6)
- openspec/changes/one-store/specs/semantic-search/spec.md (SEM-006)
- openspec/changes/one-store/specs/search/spec.md (SRCH-001)
- openspec/changes/one-store/specs/api/spec.md (API-001)
- openspec/specs/semantic-search/spec.md (SEM-003)
- openspec/specs/benchmark/spec.md (BEN-001)
- openspec/specs/eval/spec.md (EVAL-003)
- openspec/specs/web/spec.md (WEB-001, WEB-002)
- openspec/specs/mcp/spec.md (MCP-008)
- openspec/specs/contributing/spec.md (PRC-001)
</canonical_refs>

<code_context>
## Existing Code Insights

- tests/eval/bench/retrieval-gold.jsonl supplies the fixed input.
- src/mnv/mcp_query.py documents one-based positions. src/mnv/web.py uses time anchors.
- tests/test_bilingual_results.py covers existing whole-item text fields.
</code_context>

<deferred>
## Deferred Ideas

The lead owns the D7 table correction at closeout.
</deferred>
