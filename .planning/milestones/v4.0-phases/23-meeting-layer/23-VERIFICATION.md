---
phase: 23-meeting-layer
verified: 2026-12-09T11:52:25Z
status: passed
score: 4/4 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/milestones/v4.0-phases/23-meeting-layer/23-01-PLAN.md", ".planning/milestones/v4.0-phases/23-meeting-layer/23-01-SUMMARY.md", ".planning/milestones/v4.0-phases/23-meeting-layer/23-02-PLAN.md", ".planning/milestones/v4.0-phases/23-meeting-layer/23-02-SUMMARY.md", "src/mnv/layers.py", "tests/test_meeting_layer.py"]
covered_digest: "v4:sha256:47f6901eba77fc43afab46d18a4b273791959fb4180dd3555b8cb0ae8d28fa3b"
---

# Phase 23 meeting layer verification

Independent validation found a four-turn hash tie that the original checks at `51973ee` missed. Repair `34ec3a9` reproduced seconds 0, 2 and 3 before the fix and returned seconds 0, 1 and 2 afterward. The local repair checks passed. Harness independently revalidated the repaired lane and reproduced the expected selection.

| LAY-003 scenario | Evidence from tests/test_meeting_layer.py |
| --- | --- |
| Title, date, participants and duration | `test_date_prefix_and_empty_title` exercises six inputs, including leap day, invalid dates, misplaced dates and empty titles. `test_metadata_uses_retained_turns_in_stable_time_order` verifies first appearance with repeated speakers, equal timestamps, unsorted turns and a trailing blank turn. |
| Summary rule | `test_extractive_selection` covers short inputs, a zero centroid and a tie at the selection cutoff. `test_summary_prefers_earlier_turns_across_tied_topics` checks ties across distinct vectors. Plan 23-02 adds the validator's four-turn fixture, a distinct cutoff score separated by 2**-298, and nonzero vectors that cancel. Exact integer dot products preserve each distinction, and stable selection retains chronological precedence for equal scores. |
| Weekly sync metadata | `test_weekly_meeting` observes title `Weekly sync — 2026-11-03`, date `2026-11-03`, participants Anna, Marco and Priya in order, and duration 260 seconds. |
| Weekly sync summary (hash embedder) | The same test compares the complete summary with texts independently selected from the parsed transcript at 5, 62 and 104 seconds. |
| A WebVTT meeting has no title | `test_webvtt_meeting` parses the incident retro and checks title `2026-11-17-incident-retro` and participants Priya, Omar and Anna in order. |

## Wiring and cardinality

`build_meeting_layers` in `src/mnv/layers.py` builds the lower layers once, constructs one `MeetingItem` with the supplied meeting ID and returns it alongside the two lists. `test_weekly_meeting` checks all three ordered segment IDs and their parent IDs. Its recording hash embedder observes the exact singleton input made from the title, period, space and expected summary. The returned vector matches a fresh hash embedding element for element. The summary computation uses integer arithmetic and joins original utterance texts without an LLM call.

GSD's artifact check passed both implementation and test files. Its link scan reported two unresolved references. Inspection of the Python imports, calls and passing fixture tests traced both links from the TXT and VTT readers to the builder and from the builder to the injected embedder.

## Original phase checks

| Command | Result |
| --- | --- |
| `uv run pytest -q tests/test_meeting_layer.py::test_weekly_meeting tests/test_meeting_layer.py::test_webvtt_meeting tests/test_meeting_layer.py::test_summary_prefers_earlier_turns_across_tied_topics` | 3 passed |
| `uv run pytest` | 488 passed, 2 opt-in model tests deselected. All 16 meeting-layer cases passed. |
| `uv run ruff check .` | All checks passed. |

## Repair checks at `34ec3a9`

The unchanged independent reproduction printed one exact score and selected seconds 0, 1 and 2. All 19 meeting-layer tests passed, including the weekly TXT and incident VTT samples. The full default suite passed 491 tests with two opt-in model tests deselected. Locked dependency sync, Ruff and the diff whitespace check passed.

## v4.0 closeout revalidation

Harness independently validated commit `b0af5bab9826df200a6c5399f892e51e7ec9a2c0` (passed with remarks). The tested commit is an ancestor of the merged implementation at `9d8d5accef98ed7666f62739e09b8508f6bcc8f1`. [PR #52](https://github.com/SashaMarchuk/harness-eval-rag-new/pull/52)

On that merged revision, locked dependency sync and Ruff passed. The offline default test run passed 545 tests. Both cached-model tests passed in the explicit model run. Installed CLI checks covered first ingest, unchanged re-ingest, BM25 index preservation, and semantic search against stores built with both embedders.
