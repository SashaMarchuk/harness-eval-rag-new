---
phase: 23-meeting-layer
verified: 2026-12-08T22:09:13Z
status: passed
score: 4/4 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/phases/23-meeting-layer/23-01-PLAN.md", ".planning/phases/23-meeting-layer/23-01-SUMMARY.md", "src/mnv/layers.py", "tests/test_meeting_layer.py"]
covered_digest: "v4:sha256:e7b08aadb49cc47a963a5477dc6709958cf16543822b3e42e3a1de0acc2dec6f"
---

# Phase 23 meeting layer verification

**Passed** at commit `51973ee`. The five scenarios in [LAY-003](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#requirement-lay-003-meeting-layer) passed through the public Python builder. This verifies the roadmap criterion and the three additional checks in plan 23-01.

| LAY-003 scenario | Evidence from tests/test_meeting_layer.py |
| --- | --- |
| Title, date, participants and duration | `test_date_prefix_and_empty_title` exercises six inputs, including leap day, invalid dates, misplaced dates and empty titles. `test_metadata_uses_retained_turns_in_stable_time_order` verifies first appearance with repeated speakers, equal timestamps, unsorted turns and a trailing blank turn. |
| Summary rule | `test_extractive_selection` covers short inputs, a zero centroid and a tie at the selection cutoff. `test_summary_prefers_earlier_turns_across_tied_topics` checks ties across distinct vectors. In `src/mnv/layers.py:144`, ranking against the vector sum gives the same ordering as the normalized mean because their nonzero values differ by one positive scalar. A zero sum gives all turns equal scores. The stable sort preserves earlier turns and the final join restores chronological order. |
| Weekly sync metadata | `test_weekly_meeting` observes title `Weekly sync — 2026-11-03`, date `2026-11-03`, participants Anna, Marco and Priya in order, and duration 260 seconds. |
| Weekly sync summary (hash embedder) | The same test compares the complete summary with texts independently selected from the parsed transcript at 5, 62 and 104 seconds. |
| A WebVTT meeting has no title | `test_webvtt_meeting` parses the incident retro and checks title `2026-11-17-incident-retro` and participants Priya, Omar and Anna in order. |

## Wiring and cardinality

`build_meeting_layers` at `src/mnv/layers.py:153` builds the lower layers once, constructs one `MeetingItem` with the supplied meeting ID and returns it alongside the two lists. `test_weekly_meeting` checks all three ordered segment IDs and their parent IDs. Its recording hash embedder observes the exact singleton input made from the title, period, space and expected summary. The returned vector matches a fresh hash embedding element for element. The summary computation uses NumPy and joins original utterance texts without an LLM call.

GSD's artifact check passed both implementation and test files. Its link scan reported two unresolved references. Inspection of the Python imports, calls and passing fixture tests traced both links from the TXT and VTT readers to the builder and from the builder to the injected embedder.

## Executed checks

| Command | Result |
| --- | --- |
| `uv run pytest -q tests/test_meeting_layer.py::test_weekly_meeting tests/test_meeting_layer.py::test_webvtt_meeting tests/test_meeting_layer.py::test_summary_prefers_earlier_turns_across_tied_topics` | 3 passed |
| `uv run pytest` | 488 passed, 2 opt-in model tests deselected. All 16 meeting-layer cases passed. |
| `uv run ruff check .` | All checks passed. |

The phase has no outstanding acceptance gaps or human verification items.
