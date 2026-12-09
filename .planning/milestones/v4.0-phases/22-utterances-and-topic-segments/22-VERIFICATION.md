---
phase: 22-utterances-and-topic-segments
verified: 2026-12-09T11:52:25Z
status: passed
score: 4/4 must-haves verified
covered_files: [".planning/milestones/v4.0-phases/22-utterances-and-topic-segments/22-01-PLAN.md", ".planning/milestones/v4.0-phases/22-utterances-and-topic-segments/22-01-SUMMARY.md", ".planning/milestones/v4.0-phases/22-utterances-and-topic-segments/22-02-PLAN.md", ".planning/milestones/v4.0-phases/22-utterances-and-topic-segments/22-02-SUMMARY.md", "src/mnv/layers.py", "tests/test_layers.py", "tests/test_layers_model.py"]
covered_digest: "v4:sha256:54a15b488b1288890c769ff029376cb75951c6076e312d7e009d350cc61bcde0"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed: ["Zero retained utterances after filtering"]
  gaps_remaining: []
  regressions: []
---

# Phase 22 verification

**Passed at `c5e2184`.** The seven focused cases passed first. The public builder rejected empty and whitespace-only input before calling the embedder. Each valid short transcript yielded one segment. This closes the previous finding under ticket 45's clarification in comment 16.

## Acceptance evidence

The scenario names below refer to the [layers delta](../../../../openspec/changes/archive/2026-12-09-add-layered-embeddings/specs/layers/spec.md).

| Scenario | Verdict | Observed evidence |
|---|---|---|
| Weekly sync utterances | Verified | `test_sample_records` checked 13 items, Anna at 5 seconds with ID suffix `#u0001`, and `#u0013` at 260 seconds. |
| Empty utterances are skipped | Verified | The three-row case in `test_filter_and_short_meetings` retained two items with consecutive IDs. `assert_records` compared each item's speaker, time, position, text, meeting ID and embedding to the source. |
| Segment fields | Verified | `assert_records` checked ordered speakers and member IDs, joined text, embedding, ordinal ID, first and last times and both parent links. `test_short_transcript_layers` also exercised out-of-order and tied timestamps. |
| Short meetings are not split | Verified | Both zero-retained inputs raised `ValueError` before embedding. Each of the five positive retained counts produced exactly one segment with its member IDs and timestamps checked. |
| Gap similarity | Verified | `test_gap_scores` matched all four hand-calculated scores, including edge windows and zero means. It also checked the source vectors after scoring. |
| Boundaries | Verified | Four cases in `test_boundaries` exercised population deviation, cutoff equality, score ordering, earlier tied gaps and minimum spacing. |
| Long segments are split | Verified | `test_long_meeting` observed lengths [12], [3,10] and [3,3,10]. `test_long_meeting_chooses_lowest_legal_gap` observed offsets [0,7,14,19] when the first legal cut had a higher score. |
| Segments cover the meeting | Verified | For both TXT samples and the VTT sample, flattened member IDs exactly matched independently numbered, chronologically sorted source rows. Each child pointed back to the containing segment and each segment to its meeting. |
| Weekly sync, hash | Verified | Three starts at 5, 155 and 220 seconds. |
| Weekly sync, real model | Verified | The opt-in test loaded the cached pinned model offline and observed three starts at 5, 130 and 220 seconds. |
| Incident retro | Verified | The VTT reader and hash builder produced `2026-11-17-incident-retro#s01` with all six members. |

## Executed checks

| Command | Outcome |
|---|---|
| `uv run pytest -q tests/test_layers.py::test_no_kept_utterances_rejected_before_embedding tests/test_layers.py::test_filter_and_short_meetings` | 7 passed |
| `uv run pytest` | 472 passed, including all 20 default layer tests. Pytest deselected 2 opt-in model tests. |
| `HF_HUB_OFFLINE=1 uv run pytest -q -m model tests/test_layers_model.py` | 1 passed using the cached model. |
| `uv run ruff check .` | All checks passed. |

## Phase checks

The roadmap criterion and the three plan checks passed. Both readers supplied real transcript records to the builder in the fixture tests. Source text reached the injected embedder, and the segment records preserved the links back to each utterance and the meeting. Synthetic assertions exercised the split rule independently of the fixtures. Separate hash and model tests checked their expected weekly-sync boundaries.

## Advisory

None. All acceptance checks have automated evidence. Ticket 47 owns the CLI and store checks.

## v4.0 closeout revalidation

Harness independently validated commit `747e0aa5331acaaab6b3b0bd6ec6e0aef3ae0a68` (passed with remarks). The tested commit is an ancestor of the merged implementation at `9d8d5accef98ed7666f62739e09b8508f6bcc8f1`. [PR #51](https://github.com/SashaMarchuk/harness-eval-rag-new/pull/51)

On that merged revision, locked dependency sync and Ruff passed. The offline default test run passed 545 tests. Both cached-model tests passed in the explicit model run. Installed CLI checks covered first ingest, unchanged re-ingest, BM25 index preservation, and semantic search against stores built with both embedders.
