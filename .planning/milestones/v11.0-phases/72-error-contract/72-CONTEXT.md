# Phase 72: Error contract - Context

**Gathered:** 2026-12-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Ticket 167 covers group 3 of first-answer-in-minutes. The roadmap lists no phase dependencies. Ticket 184 opened the milestone.
</domain>

<decisions>
## Implementation Decisions

- D-01. Use the individual failure as the reporting unit. Ticket 167's final operator update clarifies ONB-003. Keep the existing source and meeting identities, successful output and separate warnings. Check sync file status lines separately from source diagnostics (SRC-003). Include a mixed batch in verification (ENR-002, COL-006).
- D-02. For ONB-003 debug output, use the original exception traceback where available. For a message alone, use a real traceback at the command's handling point and label that location explicitly. The final operator update supports this fallback. Apply existing redaction to the complete output (CFG-003), including the early evaluation argument path.
- D-03. Use the parser registrations as the coverage inventory. Check both CLI modules and reconcile additions under design D3 and D4. Use the working brief and assumptions in ticket comments 2 and 3 for the ONB-003 table and README. Preserve specific exit codes where applicable. Update superseded message assertions alongside the new checks.
</decisions>

<canonical_refs>
## Canonical References

- openspec/changes/first-answer-in-minutes/proposal.md
- openspec/changes/first-answer-in-minutes/design.md
- openspec/changes/first-answer-in-minutes/tasks.md
- openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md — ONB-003, ONB-004
- openspec/changes/first-answer-in-minutes/specs/mcp/spec.md — MCP-012
- openspec/specs/sources/spec.md — SRC-003
- openspec/specs/enrichment/spec.md — ENR-002
- openspec/specs/collections/spec.md — COL-006
- openspec/specs/providers/spec.md — CFG-003
</canonical_refs>

<code_context>
## Existing Code

- src/mnv/cli.py handles parser errors in main and command failures in _command_error. The batch handlers receive strings. The serve guard also returns a message directly.
- src/mnv/sources.py tracks file status in lines and source diagnostics in errors. Check both paths.
- src/mnv/admin_cli.py registers the administrative commands. tests/test_cli_route_review.py covers both usage and command errors.
</code_context>

<deferred>
No remaining decisions.
</deferred>
