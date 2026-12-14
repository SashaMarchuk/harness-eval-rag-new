# Roadmap: Meeting Notes Vectorization

## Milestones

- ✅ **v1.0 Search core** — Phases 1-11 (shipped 2026-12-06) — [archive](milestones/v1.0-ROADMAP.md)
- ✅ **v2.0 Web page and API** — Phases 12-19 (shipped 2026-12-06) — [archive](milestones/v2.0-ROADMAP.md)
- ✅ **v3.0 Search result limit** — Phase 20 (shipped 2026-12-06) — [archive](milestones/v3.0-ROADMAP.md)
- ✅ **v4.0 Layered embeddings** — Phases 21–25 (shipped 2026-12-09) — [archive](milestones/v4.0-ROADMAP.md)
- ✅ **v5.0 MCP retrieval** — Phases 27–31 (shipped 2026-12-10) — [archive](milestones/v5.0-ROADMAP.md)
- ✅ **v6.0 Providers and readers** — Phases 32–37 (shipped 2026-12-14) — [archive](milestones/v6.0-ROADMAP.md)

- 🚧 **v7.0 Collections, turn windows and hybrid search** — Phases 38–40 (active)

## v7.0 Phases

Phase order and scope follow the [OpenSpec tasks](../openspec/changes/add-collections-and-hybrid-search/tasks.md).

- [ ] Phase 38: Store format 2, windows and segments
- [ ] Phase 39: Collections, routing and duplicates
- [ ] Phase 40: Keyword and hybrid search
- [ ] Phase 41: Close milestone v7.0 (ticket #111)

## Phase Details

### Phase 38: Store format 2, windows and segments

**Goal:** Deliver [OpenSpec task group 1](../openspec/changes/add-collections-and-hybrid-search/tasks.md).
**Depends on:** Phase 37
**Requirements**: STO-001, STO-002, LAY-001, LAY-002 (removed), LAY-003, LAY-004, LAY-005, LAY-006, SEM-002 (the `terms` table build only)
**Success Criteria**:
  1. Verify the [STO-001 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md#requirement-sto-001-layer-store-and-mnv-ingest).
  2. Verify the [STO-002 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md#requirement-sto-002-re-ingest-is-idempotent).
  3. Verify the [LAY-001 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md#requirement-lay-001-utterance-layer).
  4. Verify the [LAY-003 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md#requirement-lay-003-meeting-layer).
  5. Verify the [LAY-004 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md#requirement-lay-004-turn-windows).
  6. Verify the [LAY-005 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md#requirement-lay-005-window-rows-and-headers).
  7. Verify the [LAY-006 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md#requirement-lay-006-topic-segments-over-windows).
  8. Build the `terms` table of [SEM-002](../openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md#requirement-sem-002-keyword-index-for-any-script), as [task group 1](../openspec/changes/add-collections-and-hybrid-search/tasks.md) says. Its ranking is verified in phase 40.
  9. Remove the old topic segment layer, as the [LAY-002 removal](../openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md#requirement-lay-002-topic-segment-layer) says.

<canonical_refs>
- openspec/changes/add-collections-and-hybrid-search/proposal.md
- openspec/changes/add-collections-and-hybrid-search/design.md
- openspec/changes/add-collections-and-hybrid-search/tasks.md
- openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md
- openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md
- openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md
</canonical_refs>

### Phase 39: Collections, routing and duplicates

**Goal:** Deliver [OpenSpec task group 2](../openspec/changes/add-collections-and-hybrid-search/tasks.md).
**Depends on:** Phase 38
**Requirements**: COL-001, COL-002, COL-003, COL-004, COL-005, COL-006
**Success Criteria**:
  1. Verify the [COL-001 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md#requirement-col-001-routing-rules).
  2. Verify the [COL-002 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md#requirement-col-002-classifier-pre-score).
  3. Verify the [COL-003 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md#requirement-col-003-review-and-the-privacy-gate).
  4. Verify the [COL-004 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md#requirement-col-004-duplicate-recordings).
  5. Verify the [COL-005 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md#requirement-col-005-primary-of-a-duplicate-group).
  6. Verify the [COL-006 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md#requirement-col-006-collection-stores).

<canonical_refs>
- openspec/changes/add-collections-and-hybrid-search/proposal.md
- openspec/changes/add-collections-and-hybrid-search/design.md
- openspec/changes/add-collections-and-hybrid-search/tasks.md
- openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
</canonical_refs>

### Phase 39.1: Fix duplicate links after build for unreadable kept meetings and removal-only plans (ticket #104) (INSERTED)

**Goal:** Fix ticket #104 (two Codex P2 findings on PR #103) in `src/mnv/build.py`: after any build, duplicate links come from the content the store keeps, over all retained stored meetings, unreadable ones included.
**Requirements**: COL-005, COL-006
**Depends on:** Phase 39
**Success Criteria**:
  1. Verify the [COL-005 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md#requirement-col-005-primary-of-a-duplicate-group) for a retained unreadable secondary whose primary is removed, excluded or moved (ticket #104, case 1).
  2. Verify the [COL-006 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md#requirement-col-006-collection-stores) for removal-only plans and the failed-write fallback (ticket #104, case 2).
**Plans:** 4/4 plans executed

Plans:
- [x] 39.1-01-PLAN.md — ticket #104 tests red first, then one kept map (content the store keeps) for full, removal-only and fallback duplicate links
- [x] 39.1-02-PLAN.md — gap closure: the detection date of a stored meeting comes from the stored content
- [x] 39.1-03-PLAN.md — gap closure: an unchanged (digest-equal) meeting also uses the stored date
- [x] 39.1-04-PLAN.md — gap closure: an unchanged meeting also uses the stored text; a Doc export is told from the current manifest row

<canonical_refs>
- openspec/changes/add-collections-and-hybrid-search/proposal.md
- openspec/changes/add-collections-and-hybrid-search/design.md
- openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
</canonical_refs>

### Phase 40: Keyword and hybrid search

**Goal:** Deliver [OpenSpec task group 3](../openspec/changes/add-collections-and-hybrid-search/tasks.md).
**Depends on:** Phase 39
**Requirements**: SEM-001, SEM-002, SEM-003, SEM-004, SEM-005
**Success Criteria**:
  1. Verify the [SEM-001 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md#requirement-sem-001-semantic-search-across-layers).
  2. Verify the [SEM-002 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md#requirement-sem-002-keyword-index-for-any-script).
  3. Verify the [SEM-003 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md#requirement-sem-003-hybrid-ranking).
  4. Verify the [SEM-004 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md#requirement-sem-004-find-command).
  5. Verify the [SEM-005 scenarios](../openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md#requirement-sem-005-show-a-meeting-with-positions).

<canonical_refs>
- openspec/changes/add-collections-and-hybrid-search/proposal.md
- openspec/changes/add-collections-and-hybrid-search/design.md
- openspec/changes/add-collections-and-hybrid-search/tasks.md
- openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md
- openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md
- openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md
</canonical_refs>

### Phase 41: Close milestone v7.0 (ticket #111)

**Goal:** Close milestone v7.0 as v6.0 was closed in ticket #95 (PR #97), without starting milestone 8: archive the OpenSpec change `add-collections-and-hybrid-search` into the canonical specs, and write the v7.0 milestone audit, phase archive, requirement index and MILESTONES.md entry. Planning and OpenSpec files only.
**Requirements**: none (closeout; no requirement text changes)
**Depends on:** Phase 40
**Plans:** 3/4 plans executed

Plans:
**Wave 1**
- [x] 41-01-PLAN.md — Tracer: archive the OpenSpec change with the exact strict-validation result, write the v7.0 requirement index, archive phases 38 to 40

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 41-02-PLAN.md — Write the v7.0 milestone audit (phase-to-PR map) and the v7.0 roadmap archive

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 41-03-PLAN.md — Add the v7.0 entry to MILESTONES.md and RETROSPECTIVE.md; mark v7.0 shipped in PROJECT.md

**Wave 4** *(blocked on Wave 3 completion)*
- [ ] 41-04-PLAN.md — Close STATE.md, state.json and ROADMAP.md (last), run every gate, then archive the phase 41 folder

<canonical_refs>
- openspec/changes/add-collections-and-hybrid-search/proposal.md
- openspec/changes/add-collections-and-hybrid-search/design.md
- openspec/changes/add-collections-and-hybrid-search/tasks.md
- .planning/milestones/v6.0-MILESTONE-AUDIT.md
- .planning/MILESTONES.md
</canonical_refs>
