---
phase: 22-utterances-and-topic-segments
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/mnv/layers.py
  - tests/test_layers.py
  - tests/test_layers_model.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
status: clean
---

# Phase 22 code review

Reviewed the execution through d0f9aec1 against LAY-001 and LAY-002 in the layers delta and design decisions D1, D3 and D5. No findings required a fix or disposition.

Traced the reader output through filtering, source numbering, stable time ordering and both embedding batches. Segment membership and utterance parent links are built from the same ordered slice. The tests check the resulting IDs, speakers, times, texts and vectors against the source records.

Checked the gap window offsets, zero-vector handling, population deviation, strict threshold and score ties. Compared the implementation with direct window calculations and an independent recursive boundary selector on 504 seeded inputs spanning 6 to 89 utterances. All comparisons passed.

| Command | Result |
|---|---|
| `uv run pytest` | 470 passed, 2 opt-in model tests deselected |
| `uv run pytest -m model -q tests/test_layers_model.py` | 1 passed using the pinned snapshot |
| `uv run ruff check .` | All checks passed |
