# Phase 39: Collections, routing and duplicates - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-14
**Phase:** 39-collections-routing-and-duplicates
**Areas discussed:** Review key, bare `mnv route`, rule and collection config shape, review-band duplicate pairs

Run with `--auto`: every area was auto-selected and the recommended option chosen, grounded in the cited sources.

---

## Review key

| Option | Description | Selected |
|--------|-------------|----------|
| Meeting id | Unique service-wide (SRC-004); printed first by `mnv review` | ✓ |
| `<source>/<source_file_id>` | The manifest key; awkward for Drive ids | |

**Choice:** [auto] Meeting id (recommended).

## Bare `mnv route`

| Option | Description | Selected |
|--------|-------------|----------|
| Route and store decisions, build nothing | Routing half of `mnv build` (COL-001 "When routing runs") | ✓ |
| Only `--dry-run` exists | Bare form is a usage error | |
| Same as `--dry-run` | Prints only | |

**Choice:** [auto] Route and store decisions (recommended).

## Rule and collection config shape

| Option | Description | Selected |
|--------|-------------|----------|
| Action as key (`exclude: true`, `hold: true`); collections mapping by name | Follows COL-001 literal `{folder: "eng/", collection: eng}` and `sources.<name>` | ✓ |
| `action: exclude` key | Separate action field | |

**Choice:** [auto] Action as key, mapping by name (recommended).

## Review-band duplicate pairs

| Option | Description | Selected |
|--------|-------------|----------|
| Both stored, unlinked, listed by `mnv review` | Matches COL-004 "The review band" scenario | ✓ |
| Newer meeting held until a person decides | Needs an undefined command | |

**Choice:** [auto] Both stored and listed (recommended).

## Claude's Discretion

- Module layout, output wording beyond the spec, classify score caching.

## Deferred Ideas

- Command to resolve a review-band pair (new ticket).
- README config-table rows for the new keys (phase 40).
