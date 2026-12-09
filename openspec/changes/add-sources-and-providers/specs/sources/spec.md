## ADDED Requirements

### Requirement: SRC-001 Configured sources
The configuration section `sources` SHALL list named sources of `type: folder` (field `path`) or `type: gdrive` (fields `folder_ids` and `credentials_env`, the variable holding the path of a service-account or authorized-user JSON file). A Drive source SHALL use only the scope `https://www.googleapis.com/auth/drive.readonly`, SHALL include subfolders, and SHALL export Google Docs as `text/plain`.

#### Scenario: A Drive source without network
- **GIVEN** a `gdrive` source whose client the test replaces with a fake listing one Google Doc in a subfolder and one `.vtt` file
- **WHEN** `mnv sync` runs
- **THEN** the Doc is requested as a `text/plain` export, the `.vtt` is downloaded, both are cached, and the only requested scope is `drive.readonly`

### Requirement: SRC-002 Sync and the manifest
`mnv sync [--source NAME]` SHALL copy new or changed files to `<data_dir>/cache/<source>/` (default `data_dir` `.mnv`) and record per file in `<data_dir>/manifest.duckdb`: source, source file id (relative path, or Drive file id), name, modified time, size, SHA-256 and sync time. A file with an unchanged SHA-256 SHALL be skipped. It SHALL print one line per file (`new`, `changed`, `unchanged`, `removed`, `error`); a failing file SHALL NOT stop the others and SHALL make the exit code 1.

#### Scenario: Syncing twice
- **GIVEN** a folder source over a temporary folder with two transcripts
- **WHEN** the user runs `mnv sync` twice
- **THEN** the first run prints two `new` lines, the second two `unchanged` lines, and the manifest has two rows

#### Scenario: A changed and a removed file
- **GIVEN** a synced folder source
- **WHEN** one file's content changes, another file is deleted, and `mnv sync` runs
- **THEN** the lines say `changed` and `removed`

#### Scenario: One bad file
- **GIVEN** a folder source with one readable transcript and one file the test makes unreadable
- **WHEN** `mnv sync` runs
- **THEN** the readable file is cached, the other line says `error`, and the exit code is 1

### Requirement: SRC-003 Upload and meeting keys
`mnv add <file> [--source NAME]` SHALL register one local file as a folder source would (default source `upload`). A meeting SHALL be keyed by (source, source file id), so a Drive file renamed in place keeps its meeting. The meeting id SHALL be the file name without extension, lower-cased, with each run of characters other than letters, digits and `-` replaced by `-`; on a clash inside one collection the later file SHALL get `-` and 8 hex digits of the SHA-256 of its key appended.

#### Scenario: Upload
- **WHEN** the user runs `mnv add notes/Weekly Sync.txt`
- **THEN** the manifest has a row with source `upload` and the meeting id is `weekly-sync`

#### Scenario: Meeting id clash
- **GIVEN** two sources that each hold `Weekly Sync.txt`, routed to one collection
- **WHEN** both are built
- **THEN** one meeting id is `weekly-sync` and the other is `weekly-sync-` followed by 8 hex digits

#### Scenario: Renamed on Drive
- **GIVEN** a synced Drive file that the fake client then reports with a new name and the same file id
- **WHEN** `mnv sync` runs
- **THEN** no second manifest row is created for it

### Requirement: SRC-004 Transcript readers
The system SHALL choose a reader by content, then suffix; a source `format` field and `mnv add --format` SHALL override it. Readers SHALL cover: `Speaker: text` lines with an optional time mark (`[h:mm:ss]`, `[mm:ss]`, `(h:mm:ss)`, `(mm:ss)`) before or after the speaker; WebVTT; SRT; Whisper and WhisperX JSON; DOCX read as speaker lines; and text without speakers or times, split into paragraphs.

#### Scenario: One fixture per reader
- **GIVEN** the synthetic fixtures in `tests/fixtures/formats/`, one per reader, each with its expected reader, utterance count, first speaker and first start time
- **WHEN** each is read
- **THEN** all four values match

#### Scenario: Speaker label styles
- **GIVEN** lines `[SPEAKER_00]: hello`, `[Anna 0:05] hi` and `(01:02) Marco: ok`
- **WHEN** they are read
- **THEN** the speakers are `SPEAKER_00`, `Anna` and `Marco`, and the last two start at 5 and 62 seconds

#### Scenario: WebVTT and SRT shapes
- **GIVEN** a WebVTT file with non-numeric cue ids, times without hours and `<v Name>text</v>` cues, and an SRT file with `HH:MM:SS,mmm` times
- **WHEN** they are read
- **THEN** speakers, start and end times are read from both

### Requirement: SRC-005 No lost text
Every reader SHALL accept UTF-8 with or without a byte-order mark, UTF-16 with a byte-order mark, and CRLF. Lines before the first utterance SHALL be kept as meeting metadata. A non-blank line that does not parse SHALL be appended to the previous utterance, or become an utterance without speaker when none exists. Consecutive cues of one speaker in VTT, SRT or JSON SHALL be merged when less than 2 seconds apart.

#### Scenario: Every line is kept
- **GIVEN** any fixture in `tests/fixtures/formats/`
- **WHEN** it is read
- **THEN** every word of every non-blank line after the header appears in some utterance, in order

#### Scenario: Text without punctuation or speakers
- **GIVEN** a UTF-8 file of 300 Ukrainian words with no punctuation, speakers or time marks
- **WHEN** it is read
- **THEN** every word is kept and every utterance has no speaker and no time

#### Scenario: Encodings
- **GIVEN** one transcript saved as UTF-8 with a byte-order mark, as UTF-16, and with CRLF
- **WHEN** each is read
- **THEN** the three results are equal

#### Scenario: A header block
- **GIVEN** a file whose first three lines name a title, a date and a duration, then speaker lines
- **WHEN** it is read
- **THEN** the three lines are meeting metadata and the first utterance is the first speaker line

### Requirement: SRC-006 Parse report
Each read file SHALL get a parse report: reader, utterance count, appended line numbers, utterances without speaker, utterances without time, and the share of utterances with a time. `mnv sync` and `mnv add` SHALL print a one-line summary of it. A file with zero utterances SHALL be an error, not an empty meeting.

#### Scenario: Report of a stray line
- **GIVEN** a transcript with one line that does not parse, at line 7
- **WHEN** it is read
- **THEN** the report lists line 7 as appended

#### Scenario: An empty file
- **GIVEN** a file with only blank lines
- **WHEN** it is added
- **THEN** the line says `error` and no meeting is created
