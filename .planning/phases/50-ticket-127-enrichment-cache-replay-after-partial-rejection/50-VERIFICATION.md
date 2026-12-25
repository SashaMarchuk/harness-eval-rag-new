---
phase: 50-ticket-127-enrichment-cache-replay-after-partial-rejection
verified: 2026-12-25T12:08:29Z
status: passed
score: 3/3 must-haves verified
covered_files: [".planning/phases/50-ticket-127-enrichment-cache-replay-after-partial-rejection/50-01-PLAN.md",".planning/phases/50-ticket-127-enrichment-cache-replay-after-partial-rejection/50-01-SUMMARY.md","src/mnv/enrich.py","src/mnv/enrich_items.py","tests/test_enrich_cache.py"]
covered_digest: "v4:sha256:7cc37dc8ab77a2c72a52e252eca870e83ae502f8e0873b65e841667007473d6b"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 3/3
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 50 verification — enrichment cache replay after partial rejection

Reverified ticket 127 (partial-rejection replay) at `18873d9` (reviewed transcript revision and fallback fixes). All three checks in [plan 50-01](50-01-PLAN.md) passed.

## Observable truths

| Plan check | Status | Evidence from the offline command-line tests |
| --- | --- | --- |
| 1 · ENR-005 (cache and limits) | VERIFIED | The Teams edit changed the parsed utterances. The complete segment prompts compared equal after sync and build. Preview exited 0 and printed `Planned 0 calls, 0 input tokens`. |
| 2 · ENR-003 (item identity) and ENR-005 | VERIFIED | The rebuilt store had no published items. With `max_calls: 0`, enrichment exited 0. The full DuckDB query returned only the original nonempty ID, type `decision` and text “Proceed with the release.” The decision missing its first utterance was absent. The provider log matched both original calls after preview and replay. |
| 3 · ENR-004 (item validation) | VERIFIED | The existing person test first reported one drop. After another segment named Mira, the run published her commitment in the first segment. The recorded log contained six calls across both runs. |

[OpenSpec enrichment scenarios](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md) cover the three IDs. The roadmap and requirements index identify no other phase 50 scope.

## Artifacts, wiring and data flow

GSD verified all three artifacts. Its link scan reported “Target not referenced in source” because it looked for a reference from the exception module to its caller. Inspection and both replay tests confirm the link in the other direction.

- `src/mnv/enrich_items.py:75–125` identifies permanent field errors before checking current utterances, people and quote text.
- `src/mnv/enrich.py:18,194–228,271–306,459–495` imports and catches `ItemRejected`. The planner checks each candidate against current utterances and language. It tries an exact transcript before the shared prompt and the meeting fallback. The writer stores only accepted items. It saves a separate transcript entry when it reuses or replaces a fallback. Publication uses the validated items.
- `src/mnv/enrich_cache.py:42–55` includes the prompt, schema, versions and model in cache identity. Reads check the source and schema.
- `tests/test_enrich_cache.py:273–295,434–648` uses recorded replies with networking disabled. The phase added 217 test lines and removed none.
- All three revision cases restored the complete original rows under a zero-call budget. In the fallback case, a later decision replaced the alternate reply. Restoring the earlier transcript recovered the commitment by Tomas Berg: Release. Preview and replay left the provider log unchanged.

## Behavioral checks

The verifier ran these checks on the reviewed code.

| Command | Result |
| --- | --- |
| `uv run --offline pytest -q 'tests/test_enrich_cache.py::test_boundary_replay_after_permanent_item_rejection[missing-start]'` | 1 passed |
| `uv run --offline pytest -q tests/test_enrich_cache.py::test_filtered_segment_rechecks_after_other_segment_names_person` | 1 passed |
| `uv run --offline pytest -q 'tests/test_enrich_cache.py::test_restore_partial_reply_after_boundary_edits[fallback-hit]'` | 1 passed |
| `uv run --offline pytest -q tests/test_enrich_cache.py::test_boundary_replay_after_permanent_item_rejection` | 4 passed in 3.33 seconds |
| `uv run --offline pytest -q tests/test_enrich*.py` | 101 passed in 32.80 seconds |

The verification worker ran `uv run pytest -q` (2,238 passed, 5 deselected in 261.70 seconds) and `uv run ruff check .` (all checks passed). No separate probes, unresolved debt markers, gaps or human checks were found.

## Advisory

None.
