# sources Specification

## Purpose
Collect meeting files from configured sources, read each format into utterances, and report what was read.

## Requirements

### Requirement: SRC-001 Configured sources
The section `sources` SHALL list named sources of `type: folder` (field `path`; read recursively, symlinks not followed) or `type: gdrive` (fields `folder_ids` and `credentials_env`, the variable holding the path of a service-account or authorized-user JSON file). A source MAY set `format` (a reader name) and `suffixes`. A Drive source SHALL be read-only, include subfolders and shared drives, and export Google Docs as plain text.

#### Scenario: A Drive source without network
- **GIVEN** a `gdrive` source whose client the test replaces with a fake listing one Google Doc in a subfolder and one `.vtt` file
- **WHEN** `mnv sync` runs
- **THEN** the Doc is requested as a `text/plain` export, the `.vtt` is downloaded, both are cached, the only requested scope is `drive.readonly`, and list calls set `supportsAllDrives` and `includeItemsFromAllDrives`

### Requirement: SRC-002 Accepted files
Only Google Docs and files whose suffix is in the source's `suffixes` list (default `.txt`, `.vtt`, `.srt`, `.json`, `.docx`) SHALL be read. Other files, and names starting with `.`, SHALL be skipped by sync with the line `skipped`, and refused with one error line when named directly.

#### Scenario: Other files
- **GIVEN** a folder source holding `a.txt`, `notes.md`, `.DS_Store` and `notes.pdf`
- **WHEN** `mnv sync` runs
- **THEN** `a.txt` is `new` and the three others are `skipped`; with `suffixes: [.txt, .md]` on that source, `notes.md` is also `new`

### Requirement: SRC-003 Sync and the manifest
`mnv sync [--source NAME]` SHALL copy new or changed files to `<data_dir>/cache/<source>/` (default `data_dir` `.mnv`) and record each file in the SQLite manifest `<data_dir>/manifest.sqlite` (WAL mode). An unchanged SHA-256 SHALL be skipped. A file gone from its source SHALL be marked `removed` and deleted from the cache. A failing file SHALL NOT stop the others and SHALL make the exit code 1.

#### Scenario: Manifest columns
- **WHEN** the manifest is read after a sync
- **THEN** each row has source, source file id (relative path, or Drive file id), name, modified time, size, SHA-256, first and last sync time, status and meeting id

#### Scenario: Syncing twice
- **GIVEN** a folder source over a temporary folder with two transcripts
- **WHEN** the user runs `mnv sync` twice
- **THEN** the first run prints two `new` lines, the second two `unchanged` lines, and the manifest has two rows

#### Scenario: A changed and a removed file
- **GIVEN** a synced folder source
- **WHEN** one file's content changes, another file is deleted, and `mnv sync` runs
- **THEN** the lines say `changed` and `removed`, and the removed file's cached copy no longer exists

#### Scenario: One bad file
- **GIVEN** a folder source with one readable transcript and one file the test makes unreadable
- **WHEN** `mnv sync` runs
- **THEN** the readable file is cached, the other line says `error`, and the exit code is 1

### Requirement: SRC-004 Upload and meeting ids
`mnv add <file> [--source NAME] [--format READER]` SHALL register one file as a folder source would (default source `upload`). A meeting SHALL be keyed by (source, source file id), and its id SHALL be assigned at the first sync and kept after renames and moves. Ids SHALL be unique across the whole service.

#### Scenario: The id rule
- **GIVEN** a new key whose file name is `Weekly Sync.txt`
- **WHEN** its id is assigned
- **THEN** it is the name without suffix, lower-cased, each run of characters other than letters, digits and `-` replaced by `-`, trimmed of `-` (an empty result gives `meeting`): `weekly-sync`

#### Scenario: Upload
- **WHEN** the user runs `mnv add "notes/Weekly Sync.txt"`
- **THEN** the manifest has a row with source `upload` and the meeting id is `weekly-sync`

#### Scenario: An id clash
- **GIVEN** two sources that each hold `Weekly Sync.txt`
- **WHEN** both are synced, the second later than the first
- **THEN** the first meeting id is `weekly-sync` and the second is `weekly-sync-` followed by the first 8 hex digits of the SHA-256 of `<source>\n<source file id>`

#### Scenario: Renamed on Drive
- **GIVEN** a synced Drive file that the fake client then reports with a new name and the same file id
- **WHEN** `mnv sync` runs
- **THEN** no new manifest row is created and the meeting id is unchanged

### Requirement: SRC-005 Reader choice
The reader SHALL be chosen in this order, unless a source `format` field or `mnv add --format` names one: `.docx` gives DOCX (paragraphs read as text lines); JSON with `segments` gives Whisper/WhisperX; a first non-blank line `WEBVTT` gives WebVTT; a first block `<n>` then `hh:mm:ss,mmm --> ` gives SRT; at least half of the non-blank lines being speaker lines gives speaker lines; else paragraphs without speakers.

#### Scenario: One fixture per reader
- **GIVEN** the synthetic fixtures in `tests/fixtures/formats/`, one per reader
- **WHEN** each is read without `--format`
- **THEN** the reader chosen is the one this order gives, and the utterance count, first speaker and first start time match the values stored next to the fixture

#### Scenario: WebVTT and SRT shapes
- **GIVEN** a WebVTT file with non-numeric cue ids, times without hours and `<v Name>text</v>` cues, and an SRT file with `hh:mm:ss,mmm` times
- **WHEN** they are read
- **THEN** speakers, start and end times are read from both

### Requirement: SRC-006 Speaker lines
A speaker line SHALL be `<name>: <text>`, `[<name>]: <text>` or `[<name> <time mark>] <text>`, with an optional time mark (`[h:mm:ss]`, `[mm:ss]`, `(h:mm:ss)`, `(mm:ss)`) before the name. A name SHALL be `SPEAKER_<digits>`, or 1 to 4 words and at most 40 characters that are not, and do not end in, a reserved word (see the scenario). In WebVTT and SRT the same name rule SHALL apply to a `Name:` prefix when there is no voice tag.

#### Scenario: Reserved words
- **WHEN** a name is checked
- **THEN** it is refused when it is, or ends in, `note`, `notes`, `agenda`, `summary`, `action items`, `duration`, `date`, `time`, `title`, `attendees` or `participants` (any case)

#### Scenario: Label styles
- **GIVEN** lines `[SPEAKER_00]: hello`, `[Anna 0:05] hi`, `(01:02) Marco: ok` and `Action items: Omar fixes the alert`
- **WHEN** they are read
- **THEN** the first three speakers are `SPEAKER_00`, `Anna` and `Marco`, the second and third start at 5 and 62 seconds, and the fourth line is text, not a speaker line

### Requirement: SRC-007 No lost text
Readers SHALL accept UTF-8 with or without a byte-order mark, UTF-16 with a byte-order mark, and CRLF. A non-blank text line that does not parse SHALL be appended to the previous utterance, or become an utterance without speaker when there is none and it is not a header line (SRC-008). Consecutive cues (WebVTT, SRT, JSON) SHALL be merged when they have the same non-null speaker and the next start minus the previous end is under 2 seconds.

#### Scenario: Every word is kept
- **GIVEN** any fixture in `tests/fixtures/formats/`
- **WHEN** it is read
- **THEN** every word of every cue text (WebVTT, SRT, JSON), or of the text part (after the speaker label and time mark) of every non-blank line after the header (text, DOCX), appears in some utterance, in order

#### Scenario: Text without punctuation or speakers
- **GIVEN** a UTF-8 file of 300 Ukrainian words with no punctuation, speakers or time marks
- **WHEN** it is read
- **THEN** every word is kept and every utterance has no speaker and no time

#### Scenario: Encodings
- **GIVEN** one transcript saved as UTF-8 with a byte-order mark, as UTF-16, and with CRLF
- **WHEN** each is read
- **THEN** the three results are equal

### Requirement: SRC-008 Header, title and date
In the speaker-line and DOCX readers, the non-blank lines before the first speaker line SHALL be the header, stored as metadata; other readers have only a `#` title line as header. The title SHALL be a `#` line, else the first header line that is not a date or duration, else the meeting id. The date SHALL be the first ISO date (`YYYY-MM-DD`) in the header, else at the start of the file name, else the Drive created time (UTC), else none.

#### Scenario: A header block
- **GIVEN** a file whose first three lines are `Product sync`, `2026-11-10` and `Duration: 42 min`, then speaker lines
- **WHEN** it is read
- **THEN** the title is `Product sync`, the date is 2026-11-10, the three lines are metadata, and the first utterance is the first speaker line

#### Scenario: Format syntax is not a header
- **WHEN** `data/2026-11-17-incident-retro.vtt` is read
- **THEN** it has no header lines and no title, so its title is the meeting id

#### Scenario: Date from the file name
- **GIVEN** a file `2026-11-03-weekly-sync.txt` with no date in its header
- **WHEN** it is read
- **THEN** the date is 2026-11-03

### Requirement: SRC-009 Parse report
Each read file SHALL get a parse report: reader, utterance count, appended line numbers, utterances without speaker, utterances without time, and the share of utterances with a time. `mnv sync` and `mnv add` SHALL print a one-line summary of it. A file with zero utterances SHALL be an error, not an empty meeting.

#### Scenario: Report of a stray line
- **GIVEN** a transcript with one line that does not parse, at line 7
- **WHEN** it is read
- **THEN** the report lists line 7 as appended

#### Scenario: An empty file
- **GIVEN** a `.txt` file with only blank lines
- **WHEN** it is read
- **THEN** reading fails with an error and no utterances

### Requirement: SRC-012 Markdown opt-in
`.md` SHALL be read only when listed in a source's `suffixes`, so an upgrade never widens what an existing source indexes. The example configuration and `mnv demo` SHALL list `.md`. `mnv doctor` SHALL show one `info` line for a folder source holding `.md` files it does not read.

#### Scenario: Unread Markdown
- **GIVEN** a folder source without `suffixes` holding `notes.md`
- **WHEN** `mnv doctor` runs
- **THEN** one `info` line names the source and says to add `.md` to `suffixes`, and `mnv sync` reports `notes.md` as `skipped`

### Requirement: SRC-010 Markdown transcripts
A `.md` file SHALL be read with an optional YAML front matter block whose `title` and `date` keys set the meeting title and date, followed by speaker lines (SRC-006) or, when none match, paragraphs. A Markdown heading line SHALL NOT become an utterance.

#### Scenario: Front matter and speakers
- **GIVEN** a file with front matter `title: Weekly sync` and `date: 2026-11-03`, a heading `# Notes`, and the lines `Ana: hello` and `Ben: hi`
- **WHEN** it is read
- **THEN** the meeting title is `Weekly sync`, the date is 2026-11-03, and there are two utterances by `Ana` and `Ben`

#### Scenario: No front matter
- **GIVEN** a Markdown file with two paragraphs and no speaker lines
- **WHEN** it is read
- **THEN** the title comes from SRC-008 and there are two paragraph utterances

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
