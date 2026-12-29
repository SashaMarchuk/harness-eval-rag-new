## ADDED Requirements

### Requirement: SRC-011 Whole-second start times
Every reader SHALL give the start of an utterance in whole seconds, rounded down, so a citation never starts after the words.

#### Scenario: Teams export
- **GIVEN** a Teams WebVTT export whose first cue starts at `00:00:00.250`
- **WHEN** the export is read and displayed with `mnv show`
- **THEN** the first utterance starts at 0 seconds and `mnv show` prints `00:00:00`

#### Scenario: Starts just before whole seconds
- **GIVEN** WebVTT, SRT and Whisper JSON exports with starts at 0.999 and 1.999 seconds
- **WHEN** each export is read and indexed with `mnv ingest`
- **THEN** each reader gives starts of 0 and 1 seconds and the store holds the same numbers
