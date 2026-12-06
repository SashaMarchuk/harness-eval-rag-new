# ingest Specification

## Purpose
TBD - created by archiving change add-search-core. Update Purpose after archive.

## Requirements

### Requirement: ING-001 Read plain-text transcripts
The system SHALL read a `.txt` transcript in which each utterance line has the form `[hh:mm:ss] Speaker: text`, and SHALL return the utterances in file order with speaker, start time in seconds and text. A first line starting with `#` SHALL be used as the meeting title. Lines that match neither form SHALL be skipped without failing.

#### Scenario: A plain-text transcript is read
- **WHEN** the file `data/2026-11-03-weekly-sync.txt` is read
- **THEN** the first utterance has speaker `Anna`, start time 5 and the meeting title is `Weekly sync — 2026-11-03`

### Requirement: ING-002 Read WebVTT transcripts
The system SHALL read a `.vtt` transcript, taking the start time of each cue and the speaker from the `<v Speaker>` voice tag, and SHALL return the utterances in cue order. A cue without a voice tag SHALL get the speaker `Unknown`.

#### Scenario: A WebVTT transcript is read
- **WHEN** the file `data/2026-11-17-incident-retro.vtt` is read
- **THEN** the first utterance has speaker `Priya` and start time 4

### Requirement: ING-003 Chunks keep speaker and time
The system SHALL group consecutive utterances of one meeting into chunks of at most 120 words without splitting an utterance, and each chunk SHALL keep the meeting id (the file name without extension), the list of speakers, the start time of its first utterance and its text.

#### Scenario: A meeting is chunked
- **WHEN** the weekly sync transcript is chunked
- **THEN** every chunk has the meeting id `2026-11-03-weekly-sync`, at least one speaker and a start time
