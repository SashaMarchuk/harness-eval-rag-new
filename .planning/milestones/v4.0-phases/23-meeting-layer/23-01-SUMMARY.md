---
phase: 23-meeting-layer
plan: "01"
requirements-completed: [LAY-003]
key-files:
  created: [tests/test_meeting_layer.py]
  modified: [src/mnv/layers.py]
---

# Phase 23 execution summary

The public build_meeting_layers function returns the utterances, segments and one MeetingItem. It reuses the chronological utterance vectors for extractive ranking and embeds the title and summary together.

| Task | Evidence |
| --- | --- |
| 23-01-01 | test_weekly_meeting initially failed to import the builder (b1807b2), then passed with the implementation (27e203d). It checks metadata, child links, source text and the exact embedding batch and vector. |
| 23-01-02 | test_webvtt_meeting, test_date_prefix_and_empty_title, test_metadata_uses_retained_turns_in_stable_time_order, test_extractive_selection and test_empty_transcript_rejected_before_embedding passed (dd0bb13). |

| Command | Outcome |
| --- | --- |
| uv run pytest -q tests/test_meeting_layer.py | 15 passed |
| uv run pytest -q tests/test_meeting_layer.py tests/test_layers.py | 35 passed |
| uv run pytest | 487 passed, 2 opt-in model tests deselected |
| uv run ruff check . | Passed after import sorting |
