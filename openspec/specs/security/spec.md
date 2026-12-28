# security Specification

## Purpose
Define reader limits, fuzz tests, path checks and dependency audits.

## Requirements

### Requirement: SEC-001 Reader input limits
Every reader SHALL refuse input beyond configurable limits: `limits.max_file_mb` (default 50), `limits.max_unpacked_mb` for DOCX (default 200), `limits.max_json_depth` (default 64) and `limits.max_line_chars` (default 100000). The line limit counts the characters of each line of transcript text: for Whisper JSON the lines of each segment's text, never the length of the JSON line. A refusal SHALL be one ONB-003 error naming the limit key; `mnv sync` SHALL record the file as `refused` and go on.

#### Scenario: Oversized file
- **GIVEN** `limits.max_file_mb: 1` and a 2 MB VTT file in a folder source with one valid file
- **WHEN** `mnv sync` runs
- **THEN** the large file is `refused` with a line naming `limits.max_file_mb`, the valid file is `new`, and the exit code is 0

#### Scenario: Compressed bomb
- **GIVEN** a DOCX file of under 1 MB that unpacks to more than 200 MB
- **WHEN** it is read
- **THEN** it is refused naming `limits.max_unpacked_mb` within 5 seconds and without unpacking more than the limit

#### Scenario: Deep JSON
- **GIVEN** a Whisper JSON file nested 1,000 levels deep
- **WHEN** it is read
- **THEN** it is refused naming `limits.max_json_depth`

#### Scenario: Whisper JSON on one line
- **GIVEN** a valid one-hour Whisper JSON file written on one line of more than `limits.max_line_chars` characters
- **WHEN** it is read
- **THEN** every segment is returned; with one segment text line above the limit the file is refused naming `limits.max_line_chars`

### Requirement: SEC-002 Reader fuzzing
Each reader SHALL have a property-based test that mutates its fixtures and checks that reading either returns utterances or raises the reader's documented error, never another exception, within 2 seconds per input.

#### Scenario: CI profile
- **WHEN** the default test suite runs
- **THEN** each reader's fuzz test runs at least 200 examples with a fixed seed and passes

#### Scenario: Found failures stay fixed
- **GIVEN** an input a fuzz test once failed on
- **WHEN** the suite runs
- **THEN** that input is in the reader's explicit regression examples and passes

### Requirement: SEC-003 Path checks
A path the user states on the command line or in the configuration SHALL be allowed wherever the user can read it, and SHALL be the root for everything found below it. An entry below it that leads outside SHALL be reported as `skipped`. A name that builds a path (source, collection, meeting id, Drive file id, manifest entry) SHALL be refused with one error when it leaves the folder it is placed in. No file outside a root SHALL be opened.

#### Scenario: Escape table
- **GIVEN** the test table of inputs (`../`, absolute paths, symlinks out of the root, Windows drive and UNC forms, URL-encoded `..`) for each input that has a root
- **WHEN** each row runs
- **THEN** it is refused or reported as `skipped` before any file outside the root is opened, which the test checks with an audit hook

#### Scenario: Stated path
- **GIVEN** an absolute path, a path with `..` or a symlink that the user states on the command line
- **WHEN** the command runs
- **THEN** it reads that path

### Requirement: SEC-005 Names from requests and titles
Meeting and collection names in HTTP requests and MCP calls SHALL be looked up in the store, and MCP tools SHALL take no file paths. A Google Drive title is display text: it SHALL NOT be checked as a path, and the cache name SHALL come from the file id.

#### Scenario: Drive title
- **GIVEN** Google Docs titled `Ana // Ben` and `A: review of plan`
- **WHEN** `mnv sync` runs
- **THEN** both are `new` and no file is written outside the source cache

### Requirement: SEC-004 Dependency audit
CI SHALL audit the locked dependencies for known vulnerabilities and fail when one has a fixed version available, unless it is listed in `security/audit-ignore.toml` with a reason and an expiry date that has not passed.

#### Scenario: Ignore expires
- **GIVEN** an ignore entry whose expiry date has passed
- **WHEN** the audit runs
- **THEN** it fails and names the entry
