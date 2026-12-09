# layers Specification

## Purpose
Connect precise transcript citations to the topic and meeting context they came from.

## Requirements

### Requirement: LAY-001 Utterance layer
The system SHALL turn each utterance of a transcript (read by ING-001 or ING-002) into one layer-1 item, and SHALL skip utterances whose text is empty or only whitespace. Each item SHALL have the id `<meeting_id>#u<NNNN>` (the 1-based position among kept utterances, 4 digits), the meeting id, the id of its segment (LAY-002), the position, the speaker, the start time in seconds, the text and the embedding of its text alone, without the speaker.

#### Scenario: The weekly sync utterances
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-03-weekly-sync.txt` is turned into layers
- **THEN** there are 13 utterance items, the first has id `2026-11-03-weekly-sync#u0001`, speaker `Anna` and start time 5, and the last has id `2026-11-03-weekly-sync#u0013` and start time 260

#### Scenario: Empty utterances are skipped
- **GIVEN** a transcript with three utterances whose second has only spaces as text
- **WHEN** it is turned into layers
- **THEN** there are 2 utterance items with ids ending `#u0001` and `#u0002`

### Requirement: LAY-002 Topic segment layer
The system SHALL group the utterance items of one meeting into topic segments by the breakpoint rule in the scenarios below. Segments SHALL be contiguous, in time order, without overlap, and SHALL together hold every utterance item. Each segment SHALL have the id `<meeting_id>#s<NN>` (1-based, 2 digits), the meeting id, the position, the start times of its first and last utterance, its speakers, its utterance ids, its text and the embedding of that text.

#### Scenario: Segment fields
- **GIVEN** any segment
- **WHEN** it is made
- **THEN** its speakers are in order of first appearance, its utterance ids are in time order, and its text is the utterance texts joined with one space

#### Scenario: Short meetings are not split
- **GIVEN** a meeting with fewer than 6 utterance items
- **WHEN** it is segmented
- **THEN** it is one segment

#### Scenario: Gap similarity
- **GIVEN** a meeting with `n` utterance items with embeddings `e_0` to `e_(n-1)`
- **WHEN** the gap `g` (from 1 to `n-1`, between items `g-1` and `g`) is scored
- **THEN** `left` is the mean of `e` over items `max(0, g-2)` to `g-1`, `right` is the mean over items `g` to `min(n, g+2)-1`, both are scaled to unit length (a zero vector stays zero), and `sim[g]` is their dot product

#### Scenario: Boundaries
- **GIVEN** the scores `sim` of all gaps of a meeting with at least 6 utterance items
- **WHEN** the boundaries are chosen
- **THEN** `threshold = mean(sim) - 0.5 * std(sim)` with the population standard deviation; the candidates are the gaps with `sim[g] < threshold`, taken in ascending order of `sim` (ties: smaller `g` first); a candidate becomes a boundary only when every segment would then hold at least 3 items

#### Scenario: Long segments are split
- **GIVEN** a segment with more than 12 utterance items after the boundaries are chosen
- **WHEN** segmentation finishes
- **THEN** the segment is split at its inner gap with the lowest `sim` (ties: smaller `g`) that leaves both parts with at least 3 items, and this repeats until no segment has more than 12 items

#### Scenario: Segments cover the meeting
- **GIVEN** the `hash` embedder and any transcript in `data/`
- **WHEN** it is turned into layers
- **THEN** reading the segments in order lists every utterance id of the meeting exactly once, in order

#### Scenario: The weekly sync splits into three topics (hash embedder)
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-03-weekly-sync.txt` is turned into layers
- **THEN** there are 3 segments, and they start at `00:00:05`, `00:02:35` and `00:03:40`

#### Scenario: The weekly sync splits at the billing and hiring topics (real model)
- **GIVEN** the `model2vec` embedder, in a test marked `model`
- **WHEN** `data/2026-11-03-weekly-sync.txt` is turned into layers
- **THEN** there are 3 segments, and they start at `00:00:05`, `00:02:10` and `00:03:40`

#### Scenario: The incident retro is one segment
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-17-incident-retro.vtt` (6 utterances) is turned into layers
- **THEN** there is 1 segment with id `2026-11-17-incident-retro#s01` holding all 6 utterances

### Requirement: LAY-003 Meeting layer
The system SHALL make one layer-3 item per meeting. Its id SHALL be the meeting id. It SHALL have a title, a date, the participants, the duration, an extractive summary, its segment ids in order and the embedding of `<title>. <summary>`, as the scenarios below fix.

#### Scenario: Title, date, participants and duration
- **GIVEN** any meeting
- **WHEN** its meeting item is made
- **THEN** the title is the transcript title, or the meeting id when the title is missing or empty; the date is the `YYYY-MM-DD` at the start of the meeting id when it is a valid date, else no date; the participants are the distinct speakers in order of first appearance; the duration in seconds is the start time of the last utterance

#### Scenario: Summary rule
- **GIVEN** any meeting
- **WHEN** its summary is made
- **THEN** it holds the 3 utterances (all of them when fewer) whose embeddings have the highest dot product with the unit-length mean of all utterance embeddings of the meeting (ties: the earlier utterance), written in time order and joined with one space

#### Scenario: Weekly sync metadata
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-03-weekly-sync.txt` is turned into layers
- **THEN** the meeting item has title `Weekly sync — 2026-11-03`, date `2026-11-03`, participants `Anna`, `Marco`, `Priya` in that order and duration 260

#### Scenario: Weekly sync summary (hash embedder)
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-03-weekly-sync.txt` is turned into layers
- **THEN** the summary is the texts of the utterances at `00:00:05`, `00:01:02` and `00:01:44`, in that order, joined with one space

#### Scenario: A WebVTT meeting has no title
- **GIVEN** the `hash` embedder
- **WHEN** `data/2026-11-17-incident-retro.vtt` is turned into layers
- **THEN** the meeting title is `2026-11-17-incident-retro` and the participants are `Priya`, `Omar`, `Anna`
