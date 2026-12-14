# Summary: close milestone v6.0 and start milestone v7.0 (ticket #95)

Commit 65f5643 and the follow-up commit that adds this summary.

## Done
- Task 1: wrote `.planning/milestones/v6.0-MILESTONE-AUDIT.md` (status tech_debt, 21/21 requirements, 6/6 phases).
- Task 2: ticked the 15 items in tasks.md. Ran `openspec archive add-providers-and-readers --yes`: providers and sources were created, embeddings and ingest were updated, and the change moved to `openspec/changes/archive/2026-12-14-add-providers-and-readers`. Wrote a Purpose for api, ci, contributing, index, ingest, search, web, providers and sources.
- Task 3: moved phases 32–37 to `.planning/milestones/v6.0-phases/`. Wrote `v6.0-ROADMAP.md` and `v6.0-REQUIREMENTS.md`. Added the v6.0 entries to MILESTONES.md and RETROSPECTIVE.md, and updated PROJECT.md. The phase 36 gap was already in STATE.md Deferred Items.
- Task 4: REQUIREMENTS.md lists the v7.0 IDs, each with its title and spec path: 18 at first, 19 after the corrective round below.
- Task 5: ROADMAP.md shows v7.0 active, with phases 38, 39 and 40 for task groups 1, 2 and 3. Their folders hold a `.gitkeep`.
- Task 6: updated STATE.md and state.json. config.json is unchanged.

The milestone files were written by hand on the model of PR #69 and PR #78. The GSD milestone commands were not run as commands.

## Gates
- `uv run ruff check .`: All checks passed!
- `uv run pytest`: 1714 passed, 4 deselected.
- `openspec validate --all --strict`: 17 passed, 1 failed. The promoted EMB-001 text is 889 characters, over the 500-character limit. Accepted by the ticket #95 acceptance criterion, which allows this one warning; the fix is tracked in #96.

## Corrective round (validator finding on bdf7091)

- D-04 changed: `.planning/REQUIREMENTS.md` now indexes all 19 `### Requirement:` headings of `add-collections-and-hybrid-search`. LAY-002 (Topic segment layer) is listed once, marked "(removed)", because the change removes it under `## REMOVED Requirements`.
- Phase 38 (task group 1) lists LAY-002 (removed), as tasks.md group 1 notes "LAY-002 removed".
