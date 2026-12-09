# retrieval-eval Specification

## Purpose
Measure retrieval quality on the repository’s reference meeting transcripts.

## Requirements

### Requirement: EVAL-001 Retrieval eval set and thresholds
The file `tests/eval/retrieval.json` SHALL hold the 20 questions below, each with its expected meeting id and utterance id. `mnv eval [--file F] [--store DIR]` SHALL compute three hit rates with the SEM-001 ranking and print them as `utterance_hit@5: 0.80` lines, two decimals. CI SHALL fail when, on a store from `mnv ingest data` with the `hash` embedder, `utterance_hit@5` is below 0.70 or `segment_hit@3` is below 0.80.

#### Scenario: The questions
- **GIVEN** the file `tests/eval/retrieval.json`
- **WHEN** it is read
- **THEN** it holds exactly these 20 entries (question -> expected utterance id; the meeting id is the part before `#`):
  1. `How long is the verification link valid?` -> `2026-11-03-weekly-sync#u0004`
  2. `Who owns the link lifetime change?` -> `2026-11-03-weekly-sync#u0006`
  3. `How many accounts were charged twice?` -> `2026-11-03-weekly-sync#u0007`
  4. `What caused the double charge?` -> `2026-11-03-weekly-sync#u0008`
  5. `Is there a regression test for the payment webhook?` -> `2026-11-03-weekly-sync#u0010`
  6. `Which roles are we hiring for in Q4?` -> `2026-11-03-weekly-sync#u0011`
  7. `What is the open rate of the welcome email?` -> `2026-11-03-weekly-sync#u0002`
  8. `How fast is search now?` -> `2026-11-10-product-review#u0002`
  9. `Why can't we search meeting notes yet?` -> `2026-11-10-product-review#u0004`
  10. `What did we decide about the discount banner?` -> `2026-11-10-product-review#u0009`
  11. `How many support tickets did the pricing page cause?` -> `2026-11-10-product-review#u0007`
  12. `How long was the API down?` -> `2026-11-17-incident-retro#u0001`
  13. `Why did the database run out of connections?` -> `2026-11-17-incident-retro#u0002`
  14. `Why was the alert late?` -> `2026-11-17-incident-retro#u0004`
  15. `How quickly will we update the status page next time?` -> `2026-11-17-incident-retro#u0005`
  16. `Users complained the email confirmation expired too quickly` -> `2026-11-03-weekly-sync#u0004`
  17. `customers billed two times for a yearly subscription` -> `2026-11-03-weekly-sync#u0007`
  18. `latency of the new search` -> `2026-11-10-product-review#u0002`
  19. `monitoring watched the wrong metric` -> `2026-11-17-incident-retro#u0004`
  20. `recruiting a designer before the redesign` -> `2026-11-03-weekly-sync#u0012`

#### Scenario: The metrics
- **GIVEN** a store and the eval file
- **WHEN** `mnv eval` runs
- **THEN** `utterance_hit@5` is the share of questions whose expected utterance is in the top 5 of layer `utterance`; `segment_hit@3` is the share whose expected utterance's segment is in the top 3 of layer `segment`; `meeting_hit@1` is the share whose expected meeting is first in layer `meeting`

#### Scenario: CI thresholds with the hash embedder
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** the eval test runs in `uv run pytest`
- **THEN** `utterance_hit@5` is at least 0.70 and `segment_hit@3` is at least 0.80

#### Scenario: Thresholds with the real model
- **GIVEN** a store built by `mnv ingest data` with the `model2vec` embedder, in a test marked `model`
- **WHEN** the eval test runs with `uv run pytest -m model`
- **THEN** `utterance_hit@5` is at least 0.85 and `segment_hit@3` is at least 0.90

#### Scenario: Output
- **GIVEN** a store built by `mnv ingest data`
- **WHEN** the user runs `mnv eval`
- **THEN** it prints exactly three lines, `utterance_hit@5: <x>`, `segment_hit@3: <x>` and `meeting_hit@1: <x>`, each with two decimals, and exits with code 0
