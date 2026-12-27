## MODIFIED Requirements

### Requirement: SRC-002 Accepted files
Only Google Docs and files whose suffix is in the source's `suffixes` list (default `.txt`, `.vtt`, `.srt`, `.json`, `.docx`) SHALL be read. Other files, and names starting with `.`, SHALL be skipped by sync with the line `skipped`, and refused with one error line when named directly.

#### Scenario: Other files
- **GIVEN** a folder source holding `a.txt`, `notes.md`, `.DS_Store` and `notes.pdf`
- **WHEN** `mnv sync` runs
- **THEN** `a.txt` is `new` and the three others are `skipped`; with `suffixes: [.txt, .md]` on that source, `notes.md` is also `new`

## ADDED Requirements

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
