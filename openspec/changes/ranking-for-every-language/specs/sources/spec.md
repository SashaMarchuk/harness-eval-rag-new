## ADDED Requirements

### Requirement: SRC-011 Sub-second cue times
Every reader SHALL keep cue start times with millisecond precision; a start of `00:00:00.250` SHALL be 0.25 seconds, not 0.

#### Scenario: Teams export
- **GIVEN** a WebVTT export whose first cue starts at `00:00:00.250`
- **WHEN** it is read
- **THEN** the first utterance starts at 0.25 seconds, and `mnv show` prints `00:00:00`
