---
phase: quick-261225-p44
plan: "01"
type: execute
must_haves:
  truths:
    - All three target bodies fit the limit and retain their original meaning across the body and scenarios.
wave: 1
depends_on: []
autonomous: true
requirements: [EMB-001, STO-001, STO-002]
files_modified: [openspec/specs/embeddings/spec.md, openspec/specs/store/spec.md]
---

<objective>
Shorten the three current OpenSpec requirement bodies to at most 500 characters each. Preserve their meaning and all examples. Limit product changes to the two current specifications.
</objective>

<canonical_refs>
@openspec/specs/embeddings/spec.md — EMB-001 Embedders
@openspec/specs/store/spec.md — STO-001 Layer store and mnv ingest, STO-002 Re-ingest is idempotent
</canonical_refs>

<tasks>
<task type="auto">
  <name>Shorten the current requirement bodies</name>
  <files>openspec/specs/embeddings/spec.md, openspec/specs/store/spec.md</files>
  <action>Use the OpenSpec maintenance workflow for these edits. Capture the starting Git revision. Read each named section from that revision through its final scenario. Keep a concise normative statement in each body. Move details into scenarios under the same requirement as needed. Preserve all original conditions, obligations, prohibitions, identifiers, literals, references and examples. Keep the existing titles and IDs.</action>
  <verify><automated>openspec validate --all --strict</automated></verify>
  <done>Each target passes strict specification validation and has at most 500 characters between its heading and its first scenario, after trimming outer whitespace.</done>
</task>

<task type="auto">
  <name>Compare coverage and check for regressions</name>
  <files>openspec/specs/embeddings/spec.md, openspec/specs/store/spec.md</files>
  <action>Use git diff against the captured revision. Match each original clause and example to its location in the revised section. Check the reverse mapping for new obligations. Count each trimmed body in Unicode characters using Python and assert all three counts are at most 500. Check the diff for unrelated section edits. Report counts, coverage findings and command results.</action>
  <verify><automated>git diff 88eedae6c18e7aec33f689435e7e516a616d60ec --check &amp;&amp; openspec validate --all --strict &amp;&amp; uv run pytest &amp;&amp; uv run ruff check .</automated></verify>
  <done>Every original clause and example has a counterpart, all three counts pass, and all verification commands succeed.</done>
</task>
</tasks>

<output>
Report verification results to the quick-task orchestrator.
</output>
