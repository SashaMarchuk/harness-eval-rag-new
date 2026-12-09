## MODIFIED Requirements

### Requirement: ING-001 Read plain-text transcripts
The system SHALL read a `.txt` transcript in which each utterance line has the form `[hh:mm:ss] Speaker: text`, and SHALL return the utterances in file order with speaker, start time in seconds and text. A first line starting with `#` SHALL be used as the meeting title. A non-blank line that matches neither form SHALL be handled as SRC-002 states (appended to the previous utterance and listed in the parse report), never skipped.

#### Scenario: A plain-text transcript is read
- **WHEN** the file `data/2026-11-03-weekly-sync.txt` is read
- **THEN** the first utterance has speaker `Anna`, start time 5 and the meeting title is `Weekly sync — 2026-11-03`

#### Scenario: A stray line is kept
- **GIVEN** a `.txt` transcript with a line `and one more thing` between two utterance lines
- **WHEN** it is read
- **THEN** the words `and one more thing` end the text of the first utterance, and the parse report lists that line number

### Requirement: ING-002 Read WebVTT transcripts
The system SHALL read a `.vtt` transcript, taking the start and end time of each cue, and the speaker from the `<v Speaker>` voice tag or, when there is none, from a `Name:` prefix of the cue text, and SHALL return the utterances in cue order. A cue with neither SHALL get no speaker (null) and be counted in the parse report.

#### Scenario: A WebVTT transcript is read
- **WHEN** the file `data/2026-11-17-incident-retro.vtt` is read
- **THEN** the first utterance has speaker `Priya` and start time 4

#### Scenario: A cue without a speaker
- **GIVEN** a `.vtt` file with one cue `Just text` and no voice tag or prefix
- **WHEN** it is read
- **THEN** the utterance has no speaker and the parse report counts one utterance without speaker
