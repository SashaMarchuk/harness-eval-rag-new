---
phase: 50-ticket-127-enrichment-cache-replay-after-partial-rejection
verified: 2026-12-25T11:28:59Z
status: passed
score: 3/3 must-haves verified
covered_files: [".planning/phases/50-ticket-127-enrichment-cache-replay-after-partial-rejection/50-01-PLAN.md",".planning/phases/50-ticket-127-enrichment-cache-replay-after-partial-rejection/50-01-SUMMARY.md","src/mnv/enrich.py","src/mnv/enrich_items.py","tests/test_enrich_cache.py"]
covered_digest: "v4:sha256:2d7f7b5a2db661257b6dd0a22cfe2adceaa6d03239b779edb572598a677eb73f"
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

Reverified ticket 127 (partial-rejection replay) at `289c798` (reviewed meeting-specific cache fixes). All three checks in [plan 50-01](50-01-PLAN.md) passed.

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
- `src/mnv/enrich.py:18,194–228,271–306,459–495` imports and catches `ItemRejected`. The planner checks cached items against current utterances and checks the note language. It counts missing notes and summaries. Transcript-dependent drops select the filtered key. Other accepted notes use the prompt key unless a shared reply belongs to a different context. In that case, the meeting ID and rendered prompt identify the alternate entry. Publication receives the validated items.
- `tests/test_enrich_cache.py:273–295,434–583` uses recorded replies with networking disabled. The missing-start case checks every published row and the full call log. The phase adds 151 test lines and removes none.
- The two-meeting edit case kept the original commitment and restored the other meeting's decision after rebuild and pruning. Its log stayed at three calls. The language case retained the English and Ukrainian notes with six calls overall. Both previews reported zero calls.

## Behavioral checks

| Command | Result |
| --- | --- |
| `uv run --offline pytest -q 'tests/test_enrich_cache.py::test_boundary_replay_after_permanent_item_rejection[missing-start]'` | 1 passed |
| `uv run --offline pytest -q tests/test_enrich_cache.py::test_filtered_segment_rechecks_after_other_segment_names_person` | 1 passed |
| `uv run --offline pytest -q 'tests/test_enrich_cache.py::test_identical_prompts_retain_each_meetings_valid_commitment[clean-first-edited]'` | 1 passed |
| `uv run --offline pytest -q tests/test_enrich_cache.py::test_identical_prompts_retain_each_meetings_language` | 1 passed |
| `uv run pytest -q tests/test_enrich_cache.py::test_boundary_replay_after_permanent_item_rejection` | 4 passed |
| `uv run pytest -q tests/test_enrich*.py` | 98 passed |
| `uv run pytest -q` | 2,235 passed, 5 deselected in 228.35 seconds |
| `uv run ruff check .` | All checks passed |

The verifier ran the first four checks independently. The verification worker ran the broader checks. No separate probes were declared. No disabled tests, unresolved debt markers, gaps or human checks were found.

## Advisory

None.
