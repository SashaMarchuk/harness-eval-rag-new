# Phase 58 — Ticket 162

## Scope

Group 1 only. Use BEN-001 and BEN-002 from the active change. Read D1, D2 and D5 first.

## Decisions

The working brief permits overlapping tags and a choice of supported readers and languages. Use the existing offline pytest path for the hash check and recorded default results. Run the cached model2vec measurement manually. Use absolute differences for the hash comparison.

Keep runtime code, dependencies and workflows outside the change. Roll back by reverting the phase commits.

## Sources

- openspec/changes/audit-open-alternatives/proposal.md
- openspec/changes/audit-open-alternatives/design.md
- openspec/changes/audit-open-alternatives/tasks.md
- openspec/changes/audit-open-alternatives/specs/benchmark/spec.md
- openspec/specs/eval/spec.md
