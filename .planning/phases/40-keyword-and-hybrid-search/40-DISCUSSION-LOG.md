# Phase 40: Keyword and hybrid search - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-14
**Phase:** 40-keyword-and-hybrid-search
**Mode:** `--auto`, unattended (ticket 100, grill step). Nobody answered questions. Only points settled by a source became decisions. The points without a source are open questions.
**Areas discussed:** Dependency on phase 39, Result fields under --store, mnv show default, Speaker filter, Date range end, Empty-type line, Ranking, Command options, README table

---

## Dependency on phase 39

| Option | Description | Selected |
|--------|-------------|----------|
| A: wait for ticket 99, refresh the lane | ROADMAP "Depends on: Phase 39"; tasks.md "in this order" | Settled by sources as the order |
| B: build only the `--store` paths now | SEM-004 and SEM-005 scenarios stay unmet | |
| C: define collection keys here | Out of the ticket's scope; collides with ticket 99 | |

**Outcome:** Open (OQ-1). The sources settle the order, but the code from phase 39 is missing on the lane's base. Reading B or C needs a person to approve a change of scope.

## Result fields under --store

| Option | Description | Selected |
|--------|-------------|----------|
| Store folder base name | for example `index` | |
| Fixed placeholder | for example `-` | |

**Outcome:** Open (OQ-2). No source settles it, and the two readings print different output.

## mnv show default

| Option | Description | Selected |
|--------|-------------|----------|
| Store `index` | as the `mnv semantic --store` default | |
| Every configured collection | as the `mnv find` default | |
| Usage error | one of the two options required | |

**Outcome:** Open (OQ-3).

## Speaker filter

| Option | Description | Selected |
|--------|-------------|----------|
| Exact, case-sensitive | | |
| Exact, case-insensitive | | |
| Substring | | |

**Outcome:** Open (OQ-4).

## Date range end

| Option | Description | Selected |
|--------|-------------|----------|
| `--to` inclusive | symmetric with the inclusive `--from` in the SEM-004 scenario | |
| `--to` exclusive | | |

**Outcome:** Open (OQ-5).

## Empty-type line

| Option | Description | Selected |
|--------|-------------|----------|
| Standard output, exit 0 | precedent: `openspec/specs/search/spec.md` no-match exit 0 | |
| Standard error, exit 0 | | |
| One line per empty type, or one only when all are empty | | |

**Outcome:** Open (OQ-6).

## Ranking

| Option | Description | Selected |
|--------|-------------|----------|
| One BM25 list and one vector list per store over the chosen types; per-type length statistics | SEM-003 "per store, top 50"; SEM-002 per-type lengths | ✓ |
| One list per type, then fused | | |

**Outcome:** Settled by SEM-002 and SEM-003 (D-01 to D-04).

## Command options

| Option | Description | Selected |
|--------|-------------|----------|
| `--store` and `--collection` mutually exclusive | SEM-004 "or"; SEM-005 `[--store DIR \| --collection NAME]` | ✓ |
| Both allowed together | | |

**Outcome:** Settled (D-05).

## README table

| Option | Description | Selected |
|--------|-------------|----------|
| Each phase adds rows for its own keys; phase 40 checks completeness | tests/test_config_docs.py requires the README to match the loader at every commit | ✓ |
| Phase 40 adds every milestone 7 key | conflicts with that test for phase 39's commits | |

**Outcome:** Settled (D-10).

## Claude's Discretion

- Module layout and the SQL shape of the BM25 query.
- The internal hit type.

## Deferred Ideas

None.

## Second pass (2026-12-14, after the operator answer)

- OQ-1 (wait for phase 39 or ship `--store` only): answered by the operator on ticket 100, comment 6: wait. Recorded as D-11.
- Phase 39 is still not on this lane: `origin/main` is at `e495b81`, no ticket 99 PR exists, and ticket 99 is blocked in its own grill step.
- OQ-2 to OQ-6: re-read the SEM-004 and SEM-005 delta spec text, COL-006 and design.md. None of them settles these points. They stay open. The operator answer did not cover them.
