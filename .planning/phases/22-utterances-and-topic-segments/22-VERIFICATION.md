---
phase: 22-utterances-and-topic-segments
verified: 2026-12-08T21:45:27Z
status: gaps_found
score: 3/4 must-haves verified
covered_files: [".planning/phases/22-utterances-and-topic-segments/22-01-PLAN.md", ".planning/phases/22-utterances-and-topic-segments/22-01-SUMMARY.md", "src/mnv/layers.py", "tests/test_layers.py", "tests/test_layers_model.py"]
covered_digest: "v4:sha256:76b24197bc7872e388ab78af34f8b9ebbb1084848513bcda44b8ccd24cae82f6"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "LAY-002, Short meetings are not split"
    status: failed
    reason: "The empty TXT reader output has zero utterance items. The builder returns zero segments and the scenario specifies one."
    artifacts:
      - path: src/mnv/layers.py
        issue: "Lines 78–79 return two empty lists."
      - path: tests/test_layers.py
        issue: "Line 65 expects zero segments for empty and all-blank inputs."
    missing:
      - "Align the zero-item outcome and its test with the canonical short-meeting scenario. If zero is intended as an exception, record it in the canonical specification."
---

# Phase 22 verification

**Result.** LAY-001 passed. LAY-002 has one reproducible gap in the short-meeting scenario. A fresh call to the TXT reader on an empty file succeeded. Passing its result to the public builder produced zero segments. The planning research at line 93 labels that behavior an assumption. Empty segments also have no first or last member to supply timestamps. The canonical scenario gives no exception for zero.

## Acceptance evidence

Scenario names refer to the [layers delta](../../../../openspec/changes/add-layered-embeddings/specs/layers/spec.md). The tests below ran on the ticket branch.

| Scenario | Verdict | Observed evidence |
|---|---|---|
| Weekly sync utterances | Verified | `test_sample_records` checked 13 items, Anna at 5 seconds with ID suffix `#u0001`, and `#u0013` at 260 seconds. |
| Empty utterances are skipped | Verified | The three-row case in `test_filter_and_short_meetings` retained two items with consecutive IDs. `assert_records` compared each item's speaker, time, position, text, meeting ID and embedding to the source. |
| Segment fields | Verified | `assert_records` checked ordered speakers and member IDs, joined text, embedding, ordinal ID, first and last times and both parent links. `test_short_transcript_layers` also exercised out-of-order and tied timestamps. |
| Short meetings are not split | **Failed at zero** | Positive short inputs produced one segment. An empty TXT produced zero. The reader and builder accepted the input. The empty and all-blank test cases expect zero segments. |
| Gap similarity | Verified | `test_gap_scores` matched all four hand-calculated scores, including edge windows and zero means. It also checked the source vectors after scoring. |
| Boundaries | Verified | Four cases in `test_boundaries` exercised population deviation, cutoff equality, score ordering, earlier tied gaps and minimum spacing. |
| Long segments are split | Verified | `test_long_meeting` observed lengths [12], [3,10] and [3,3,10]. `test_long_meeting_chooses_lowest_legal_gap` observed offsets [0,7,14,19] when the first legal cut had a higher score. |
| Segments cover the meeting | Verified | For both TXT samples and the VTT sample, flattened member IDs exactly matched independently numbered, chronologically sorted source rows. Each child pointed back to the containing segment and each segment to its meeting. |
| Weekly sync, hash | Verified | Three starts at 5, 155 and 220 seconds. |
| Weekly sync, real model | Verified | The opt-in test loaded the cached pinned model offline and observed three starts at 5, 130 and 220 seconds. |
| Incident retro | Verified | The VTT reader and hash builder produced `2026-11-17-incident-retro#s01` with all six members. |

## Commands

| Check | Outcome |
|---|---|
| `uv run pytest` | 470 passed, 2 opt-in tests deselected. All 18 offline layer test cases passed. |
| `HF_HUB_OFFLINE=1 uv run pytest -q -m model tests/test_layers_model.py` | 1 passed. |
| `uv run ruff check .` | All checks passed. |
| `uv run python` calling `read_transcript` on a temporary empty TXT and `build_layers("empty", transcript, get_embedder("hash"))` | Source, layer 1 and layer 2 counts were respectively 0, 0 and 0. |

## Phase evidence

The roadmap scenario check failed on the reproduced zero-item input. All three plan checks passed (parent traversal from both readers, fixture and synthetic assertions, and the two weekly-sync backends). The test suite's empty-input expectation explains its green result.

GSD's artifact query found all three declared files. Its key-link scan missed the Python module imports. Direct inspection and passing integration tests confirmed all three connections: parsed utterances reach the builder, utterance and segment texts reach the injected embedder, and the marked test invokes the builder with actual model output. No external service or manual UI check applies. The tests compare to hand-calculated scores, source records and literal fixture boundaries. The sole contradictory assertion is identified above. No phase CONTEXT decision file or shell probe was declared.
