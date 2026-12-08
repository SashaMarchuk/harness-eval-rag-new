---
phase: "23"
slug: meeting-layer
status: passed
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-09"
---

# Phase 23 validation

## Test infrastructure

Use the existing pytest harness and hash backend. Add focused cases to the proposed `tests/test_meeting_layer.py` and exercise the public composition of all three layers. Keep the previously shipped two-layer caller and its assertions in the regression run.

## LAY-003 scenario map

Task `23-01-01` covers the two weekly sync rows. Task `23-01-02` covers the title/date/participants/duration, summary rule and WebVTT rows, together with the existing empty-input boundary.

| Canonical scenario | Evidence to collect |
|---|---|
| [Title, date, participants and duration](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-title-date-participants-and-duration) | Construct an out-of-order transcript with a repeated speaker, tied starts, a filtered row and an empty title. Exercise a valid leap day, impossible date, malformed or misplaced prefix, compact date and ISO week date. Compare against literal expectations. |
| [Summary rule](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-summary-rule) | Use short transcripts and four distinct stop-word texts for an observable zero-centroid tie. Add a case where score order differs from time order and a nonzero score tie crosses the selection cutoff. Assert complete summary strings. |
| [Weekly sync metadata](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-weekly-sync-metadata) | Pass the TXT sample through the reader and builder. Compare literal metadata and the ordered child IDs, then check each segment's parent against the returned meeting ID. |
| [Weekly sync summary](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-weekly-sync-summary-hash-embedder) | Assemble the oracle directly from the sample text at the three specified times. Compare the meeting vector with a separate hash embedding of the exact expected input. A recording backend can also check the literal string, including punctuation that the hash backend discards. |
| [WebVTT meeting](../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md#scenario-a-webvtt-meeting-has-no-title) | Read the VTT sample and assert its expected fallback title and speaker order. |

## Run schedule

| Stage | Command | Evidence |
|---|---|---|
| Each task | `uv run pytest -q tests/test_meeting_layer.py` | First a failing assertion or import, then passing cases after implementation |
| Layer integration | `uv run pytest -q tests/test_meeting_layer.py tests/test_layers.py` | New record alongside the existing public API, lower-layer links and empty-input handling |
| End of wave | `uv run pytest` and `uv run ruff check .` | Full default suite and lint |

## Wave 0 and sign-off

- [x] Add the focused module during the first implementation task.
- [x] Record passing focused checks for each of the five scenario references.
- [x] Record the full default suite and lint outcomes.

Results for all five scenarios and the full suite are recorded in [phase verification](23-VERIFICATION.md).
