---
phase: 38-store-format-2-windows-and-segments
plan: 08
subsystem: testing
tags: [segments, lay-006, eval, model2vec, duckdb]

requires:
  - phase: 38-store-format-2-windows-and-segments
    provides: "38-01/38-05 build_meeting_layers with LAY-006 segments over windows and D-11 empty segments; 38-02 topics.txt fixture; 38-04 long-turn pieces"
provides:
  - "tests/test_segments.py: LAY-006 three topics, long-segment split and D-11 checks on real windows"
  - "test_three_topics_model_segments: the three-topic split under model2vec with cached weights"
  - "test_sample_segment_hit_is_one_on_format_2: hash sample segment_hit@3 = 1.00"
  - "Measured mnv eval numbers on format 2 for the PR (D-09)"
affects: [39, 40, ship]

actuals:
  tokens: 1800
  tasks: 2
  commits: 2
plan_head_before: e7db54d092d1f678e684243c48125eecd1f57fd3
plan_head_after: 127d788d6ddce0c8d284bebbbd698acf74c0929d

tech-stack:
  added: []
  patterns:
    - "Store-level D-11 checks read segments and windows back from DuckDB and compare the segment embedding to the unit mean of the stored window embeddings with assert_allclose (float32)"

key-files:
  created:
    - tests/test_segments.py
  modified:
    - tests/test_layers_model.py
    - tests/test_eval.py
    - .planning/phases/38-store-format-2-windows-and-segments/deferred-items.md

key-decisions:
  - "38-08: src/mnv/layers.py unchanged; every LAY-006 and D-11 check passed on the code from plans 38-01, 38-04 and 38-05, so the plan's tests went in as test-only commits"
  - "38-08 (D-09): format 2 eval numbers are hash 0.80 / 1.00 / 0.75 and model2vec 0.95 / 1.00 / 0.80 (utterance_hit@5 / segment_hit@3 / meeting_hit@1); both meet EVAL-001"

patterns-established:
  - "Eval numbers for a PR are measured on scratch stores outside the repo, with --store on both ingest and eval and HF_HUB_OFFLINE=1 for model2vec"

requirements-completed: [LAY-006, LAY-002]

coverage:
  - id: D1
    description: "Three-topic fixture gives 24 windows and 3 segments starting at topics#w0001, w0009, w0017, with exact once-in-order cover (hash)"
    requirement: LAY-006
    verification:
      - kind: unit
        ref: "tests/test_segments.py#test_three_topics_segment_at_topic_starts"
        status: pass
    human_judgment: false
  - id: D2
    description: "20 equal 150-token windows split at w0004 and w0007 with the default limit 15; limit 20 keeps one segment"
    requirement: LAY-006
    verification:
      - kind: unit
        ref: "tests/test_segments.py#test_long_segment_split_at_segment_max_windows"
        status: pass
    human_judgment: false
  - id: D3
    description: "D-11: one speakerless 1,200 or 3,200 token turn ingests; segments without an utterance have [] ids, empty text, NULL times, window speakers and the unit mean of window vectors"
    requirement: LAY-006
    verification:
      - kind: integration
        ref: "tests/test_segments.py#test_speakerless_long_turn_segments"
        status: pass
    human_judgment: false
  - id: D4
    description: "Three-topic split holds under model2vec with cached weights only"
    requirement: LAY-006
    verification:
      - kind: unit
        ref: "tests/test_layers_model.py#test_three_topics_model_segments"
        status: pass
    human_judgment: false
  - id: D5
    description: "Format 2 hash sample store gives segment_hit@3 = 1.00 and still meets EVAL-001; model2vec meets its thresholds"
    requirement: LAY-006
    verification:
      - kind: integration
        ref: "tests/test_eval.py#test_sample_segment_hit_is_one_on_format_2"
        status: pass
      - kind: integration
        ref: "tests/test_eval.py#test_hash_thresholds"
        status: pass
      - kind: integration
        ref: "tests/test_eval.py#test_model2vec_thresholds"
        status: pass
    human_judgment: false
  - id: D6
    description: "LAY-002 (old segments over single utterances) is removed: segments are built over windows only"
    requirement: LAY-002
    verification:
      - kind: unit
        ref: "tests/test_segments.py#test_three_topics_segment_at_topic_starts"
        status: pass
    human_judgment: false

duration: 11 min
completed: 2026-12-14
status: complete
---

# Phase 38 Plan 08: Segments over windows and format 2 eval numbers Summary

**LAY-006 segment tests on the three-topic fixture, 20 equal windows and single long turns (D-11), the three-topic split under model2vec, and measured format 2 eval rates: hash 0.80 / 1.00 / 0.75, model2vec 0.95 / 1.00 / 0.80**

## Performance

- **Duration:** 11 min
- **Started:** 2026-12-14T07:29:53Z
- **Completed:** 2026-12-14T07:40:33Z
- **Tasks:** 2
- **Files modified:** 3 test files (plus `deferred-items.md`)

## Accomplishments

- `tests/test_segments.py` checks LAY-006 (topic segments over windows) on meetings with many windows:
  - The three-topic fixture gives 24 windows and 3 segments that start at `topics#w0001`, `topics#w0009` and `topics#w0017`. Window and utterance ids each appear once, in order.
  - 20 identical 150-token speakerless utterances give 20 windows. With the default limit of 15 the segments start at `m#w0001`, `m#w0004` and `m#w0007`. With `segment_max_windows=20` they stay one segment.
  - One speakerless turn of 1,200 tokens (6 windows) or 3,200 tokens (16 windows) is ingested through `mnv.store.ingest`. It is read back from DuckDB. Each segment that owns no utterance has the D-11 fields.
- `test_three_topics_model_segments` gives the same three segment starts with model2vec. It reads cached weights only (`local_files_only=True`).
- `test_sample_segment_hit_is_one_on_format_2` pins `segment_hit@3` at 1.00 on the hash sample store. The EVAL-001 threshold tests are unchanged.

## Eval numbers for the PR

The numbers come from `mnv eval` on stores built by `mnv ingest data`. Both stores were scratch stores outside the repo. The model2vec run used `HF_HUB_OFFLINE=1` and the cached pinned weights. Both scratch stores were deleted, and `git status` stayed clean.

| Embedder | Metric | Format 2 (this phase) | Format 1 baseline | EVAL-001 threshold | Result |
|----------|--------|----------------------|-------------------|--------------------|--------|
| hash | utterance_hit@5 | 0.80 | 0.80 | >= 0.70 | pass |
| hash | segment_hit@3 | 1.00 | 0.90 | >= 0.80 | pass |
| hash | meeting_hit@1 | 0.75 | 0.75 | none | — |
| model2vec | utterance_hit@5 | 0.95 | 0.95 | >= 0.85 | pass |
| model2vec | segment_hit@3 | 1.00 | 1.00 | >= 0.90 | pass |
| model2vec | meeting_hit@1 | 0.80 | 0.80 | none | — |

Hash `segment_hit@3` rose from 0.90 to 1.00. Each sample meeting now has fewer than 6 windows, so each is one segment (LAY-006 "The sample meetings"). The other rates did not change.

## Task Commits

1. **Task 1: LAY-006 segments over windows and D-11** - `8d2837d` (test)
2. **Task 2: model three-topic test and format 2 eval check** - `127d788` (test)

**Plan metadata:** recorded in the docs(38-08) commit that adds this file.

## Files Created/Modified

- `tests/test_segments.py` (new): the three LAY-006 scenario tests over windows, including D-11.
- `tests/test_layers_model.py`: adds `test_three_topics_model_segments` (model-marked).
- `tests/test_eval.py`: adds `test_sample_segment_hit_is_one_on_format_2`.
- `.planning/phases/38-store-format-2-windows-and-segments/deferred-items.md`: logs the recurring `test_command_provider` timing flake.

## Decisions Made

- `src/mnv/layers.py` is unchanged. A probe before any test was written showed that plans 38-01, 38-04 and 38-05 already meet every expected value. The plan allowed this, because it changes `layers.py` "only if a D-11 test exposes a defect".
- The 3,200-token test asserts what the plan states: 16 windows, at least 2 segments, and at least one segment with no utterance. The current 3/8/5 window split comes from hash scores, so the test does not pin it.
- The scratch stores for the eval numbers were made in the session scratch folder, not with a bare `mktemp -d`. Both are still outside the repo and were deleted after the run.
- The model gate and the model2vec measurement ran with `HF_HUB_OFFLINE=1`. This adds a second guard on top of `local_files_only=True`, so no run could reach the Hugging Face hub.

## TDD Gate Compliance

The plan is `type: execute`, and `workflow.tdd_mode` is off, so the TDD gate is not enforced. Both tasks carry `tdd="true"`, but no test failed for the planned reason. The behavior already existed, which is the "unexpected GREEN" case of `tdd.md`. The investigation found that plans 38-01, 38-04 and 38-05 built the behavior, so no `feat` commit follows. At HEAD before this plan, `tests/test_segments.py` did not exist. The planned `-k sample_segment_hit` selection matched no test.

One test failed on its first run because of a test bug: a DuckDB connection is not iterable. The read now calls `.fetchall()`. That failure was not RED evidence.

## Deviations from Plan

None. The plan was executed as written.

## Issues Encountered

- **Timing flake (out of scope, logged in `deferred-items.md`).** Two of three full `uv run pytest -q` runs each failed one test in `tests/test_command_provider.py`. The first was `test_timeout_stops_launcher_work_before_queued_command[reparented-group]`, the second was `test_short_timeout_releases_slot_for_later_calls`. Each passed alone, and the whole file passed 57 of 57. The third full run passed. These tests give a Python subprocess a 1-second limit, and the machine load average was about 4. Plan 38-01 logged the same flake in a third test of this file. This plan changed no code that those tests import.

## Gate Results

| Command | Result |
|---------|--------|
| `uv run pytest tests/test_segments.py -q` | 4 passed |
| `uv run pytest tests/test_eval.py -q -k sample_segment_hit` | 1 passed |
| `HF_HUB_OFFLINE=1 uv run pytest -m model tests/test_layers_model.py tests/test_eval.py -q` | 4 passed, no download |
| `uv run pytest -q` (final run) | 1826 passed, 5 deselected |
| `HF_HUB_OFFLINE=1 uv run pytest -m model -q` | 5 passed, 1826 deselected |
| `uv run ruff check .` | All checks passed |
| `git diff --quiet 374530a..HEAD -- src/mnv/web.py src/mnv/api.py` (D-17) | exit 0 |

The model gate ran with `HF_HUB_OFFLINE=1`, so no network call could reach the Hugging Face hub. The pinned snapshot `bf8b056651a2c21b8d2565580b8569da283cab23` was already in the cache, so nothing was downloaded.

## PRC-001 (screenshots)

Per D-17, this phase changes no page the user sees. No file under `src/mnv/web.py`, `src/mnv/api.py`, templates or static files changed since `374530a`, so the PR needs no screenshot.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

- Phase 38 is complete: all 8 plans have a SUMMARY.
- STO-002 (re-ingest is idempotent) stays open. Phase 39 builds `mnv build`, and phase 40 adds the openai query refusal.

---
*Phase: 38-store-format-2-windows-and-segments*
*Completed: 2026-12-14*

## Self-Check: PASSED

- `tests/test_segments.py` exists; commits `8d2837d` and `127d788` are on this branch.
