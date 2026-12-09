## ADDED Requirements

### Requirement: COL-001 Routing rules
The configuration SHALL name collections, each with an optional one-sentence `description`, and an ordered list `routing.rules`. A rule SHALL hold conditions on `source`, `folder` (path prefix), `name`, `participants` or `keywords` (case-insensitive regular expressions; `keywords` over the first 5,000 characters) and one action: `collection: NAME`, `exclude` or `hold`. The first rule whose conditions all match SHALL decide; with none matching the file SHALL be held.

#### Scenario: First matching rule wins
- **GIVEN** rules `[{folder: "eng/", collection: eng}, {keywords: "invoice", collection: finance}]` and a file in `eng/` that mentions `invoice`
- **WHEN** routing runs
- **THEN** the file goes to `eng`, and `mnv route --dry-run` names rule 1

#### Scenario: Nothing matches
- **GIVEN** the `classify` role is off and a file that no rule matches
- **WHEN** routing runs
- **THEN** the file is held with the reason `no rule matched`

### Requirement: COL-002 Classifier pre-score
When the `classify` role is on, a file that no rule decides SHALL be scored with the question `Does this meeting belong here: <description>?` for each collection with a description, on its first 5,000 characters. It SHALL go to the best collection when that score is at least `routing.classify_threshold` (default 0.8) and at least 0.2 above the next; otherwise it SHALL be held with the scores.

#### Scenario: A confident score
- **GIVEN** a fake `classify` command returning 0.92 for `eng` and 0.10 for `finance`
- **WHEN** an unmatched file is routed
- **THEN** it goes to `eng`

#### Scenario: An unsure score
- **GIVEN** a fake `classify` command returning 0.85 for `eng` and 0.75 for `finance`
- **WHEN** an unmatched file is routed
- **THEN** it is held and `mnv review` shows both scores

### Requirement: COL-003 Review and the privacy gate
`mnv review` SHALL list held files with source, name, date, reason and scores, and `mnv review <key> --collection NAME|--exclude` SHALL record a person's decision, which SHALL win over rules and scores on every later sync. Held and excluded files SHALL NOT be embedded, stored in a collection, or sent to any provider except the `classify` pre-score. `mnv route --dry-run` SHALL print each decision and its rule without changing anything.

#### Scenario: A person decides
- **GIVEN** a held file
- **WHEN** the user runs `mnv review <key> --collection finance`, then the file changes and `mnv sync` and `mnv build` run again
- **THEN** the file is in `finance` both times, whatever the rules say

#### Scenario: Held files never reach a model
- **GIVEN** a held file, and a fake `embed` server and fake `summarize` command that record every text they receive
- **WHEN** sync, routing and the build run
- **THEN** no text of the held file reaches either fake

### Requirement: COL-004 Duplicate recordings
Inside one collection two meetings SHALL be linked as duplicates when the SHA-256 of their normalized text is equal (NFKC, case-folded, speaker labels and time marks removed, whitespace collapsed), or when their dates are equal, their known durations differ by at most 10 percent and the Jaccard similarity of their word 3-shingles is at least `duplicates.threshold` (0.5). A similarity from `duplicates.review_threshold` (0.3) up to the threshold SHALL hold the pair for review.

#### Scenario: An exact copy
- **GIVEN** one transcript in two sources routed to one collection, one copy with CRLF
- **WHEN** the build runs
- **THEN** the two meetings are linked

#### Scenario: A second transcription
- **GIVEN** a synthetic meeting and a copy with about 15 percent of its words changed and the same date
- **WHEN** the build runs
- **THEN** the two are linked

#### Scenario: Two meetings on one day
- **GIVEN** two different synthetic meetings with the same date
- **WHEN** the build runs
- **THEN** they are not linked

### Requirement: COL-005 Primary of a duplicate group
Links SHALL NOT merge content and SHALL NOT cross collections. The primary of a group SHALL be the meeting whose source comes first in `duplicates.source_priority`, ties broken by the earlier first sync; when it is removed, the next SHALL become primary. Non-primary meetings SHALL be stored but left out of search unless duplicates are asked for.

#### Scenario: Source priority
- **GIVEN** linked meetings from sources `recorder` and `notes`, and `source_priority: [notes, recorder]`
- **WHEN** the build runs
- **THEN** the `notes` meeting is primary

#### Scenario: Different collections
- **GIVEN** an exact copy of one transcript routed to two collections
- **WHEN** the build runs
- **THEN** no link exists and each collection stores its copy

### Requirement: COL-006 Collection stores
`mnv build [--collection NAME]` SHALL ingest the routed meetings of each collection into the self-contained store `<index_dir>/<collection>/layers.duckdb` (default `index_dir` `index`) with the transaction, idempotency and embedder rules of STO-001 and STO-002, and SHALL remove meetings whose file was removed or routed elsewhere. `mnv ingest <path> --store DIR` SHALL keep working for one store.

#### Scenario: Two collections
- **GIVEN** routed files in `eng` and `finance`
- **WHEN** the user runs `mnv build`
- **THEN** `index/eng/layers.duckdb` and `index/finance/layers.duckdb` exist and each holds only its own meetings

#### Scenario: A file moves
- **GIVEN** a built meeting in `eng`
- **WHEN** a person routes its file to `finance` and `mnv build` runs
- **THEN** the meeting is in `finance` and none of its rows remain in `eng`
