---
phase: 22-utterances-and-topic-segments
plan: "01"
requirements-completed: [LAY-001, LAY-002]
---

# Phase 22 execution

All three tasks in plan 22-01 ran on the assigned harness branch. The public Python entry point is `mnv.layers.build_layers(meeting_id, transcript, embedder)`. Empty input returns two empty lists. For unordered input, utterance IDs retain their source ordinals and segment membership follows stable timestamp order.

| Scenario in the layers delta | Passing test |
|---|---|
| Weekly sync utterances, coverage, weekly hash splits, incident retro | test_sample_records |
| Empty utterances, short meetings | test_filter_and_short_meetings |
| Segment fields | test_short_transcript_layers and test_sample_records |
| Gap similarity | test_gap_scores |
| Boundaries | test_boundaries |
| Long segments | test_long_meeting and test_long_meeting_chooses_lowest_legal_gap |
| Weekly real-model splits | test_weekly_sync_model_segments |

Each task began with a failing focused check. Task 1 initially lacked the module and task 2 lacked the scoring helpers. Task 3 initially failed three forced-split cases. After each implementation, `uv run pytest -q tests/test_layers.py` passed 6, 14 and 18 tests respectively.

| Command | Result |
|---|---|
| uv run pytest --collect-only -q tests/test_layers.py tests/test_layers_model.py | 18 offline tests selected |
| uv run pytest -m model --collect-only -q tests/test_layers.py tests/test_layers_model.py | 1 real-model test selected |
| uv run pytest -m model -q tests/test_layers_model.py | 1 passed, segment starts at 5, 130 and 220 seconds |
| uv run pytest | 470 passed, 2 deselected |
| uv run pytest -m model | 2 passed, 470 deselected |
| uv run ruff check . | All checks passed after using itertools.pairwise for adjacent boundaries |
