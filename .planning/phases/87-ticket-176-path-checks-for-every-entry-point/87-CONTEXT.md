# Phase 87 — Path checks for every entry point

<domain>
## Phase Boundary

Ticket 176, group 3 of quality-and-security, in milestone 12. The roadmap records phase 79 as the dependency. The ticket excludes translation and ranking changes.
</domain>

<decisions>
## Implementation Decisions

Use the binding interpretation in ticket 176, comment 3. The lead owns the pending spec correction.

- **D-01:** For SEC-003 (path checks), use the local authority decision in comment 3, rule 1. Match CLI and configuration cases to CFG-001 (configuration lookup), SRC-001 (configured sources) and SRC-004 (add and meeting IDs).
- **D-02:** For SEC-003 folder walks, use rule 2. Keep the existing SRC-001 traversal policy. An internal link can pass containment without requiring traversal. Use SRC-002 (accepted files) for skip reporting.
- **D-03:** For SEC-003 derived names, use rule 3. Distinguish SRC-003 (sync manifest) relative source IDs from cache paths. Check stored paths against the expected source cache before reuse, including cleanup. Preserve SRC-004 identity across moves.
- **D-04:** For SEC-003 HTTP inputs, use rule 4. Review upload names, store lookups and packaged assets separately. Keep URL decoding at the request boundary.
- **D-05:** For SEC-003 agent inputs, use rule 5 with MCP-004 (query limits), MCP-008 (search), MCP-009 (get) and MCP-010 (shared server). Keep SQL checks separate from identifier checks.
- **D-06:** For SEC-003 archive handling, use rule 6 alongside SRC-005 (reader choice).
- **D-07:** Use the SEC-003 escape table with the final paragraph of comment 3. Pair refusal cases with local acceptance cases. Use the ticket's audit hook, README and offline checks during execution.
</decisions>

<canonical_refs>
## Canonical References

- openspec/changes/quality-and-security/proposal.md
- openspec/changes/quality-and-security/design.md
- openspec/changes/quality-and-security/tasks.md
- openspec/changes/quality-and-security/specs/security/spec.md — SEC-003
- openspec/specs/sources/spec.md
- openspec/specs/providers/spec.md
- openspec/specs/mcp/spec.md
- Ticket 176, body and comment 3 (lead decision).
</canonical_refs>

<code_context>
## Existing Code Insights

- src/mnv/sources.py handles traversal and stale cache removal. src/mnv/routing.py reads stored cache paths.
- src/mnv/cli.py imports src/mnv/upload.py for local add. Trace HTTP inputs independently.
- src/mnv/store.py configures guarded connections. src/mnv/docx_text.py handles archive errors.
</code_context>

<deferred>
## Deferred Ideas

None.
</deferred>
