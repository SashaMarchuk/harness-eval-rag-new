## ADDED Requirements

### Requirement: SEM-002 Keyword index for any script
Each store SHALL keep a DuckDB full-text index per item type (window: header and text; utterance and segment: text; meeting: title and summary) with `stemmer='none'`, lower case, stripped accents, and an `ignore` pattern matching any run of characters other than Unicode letters, digits and the apostrophes `'` and `’`. The index SHALL be rebuilt whenever the store changes.

#### Scenario: Cyrillic keywords
- **GIVEN** a store built with the `hash` embedder from a synthetic Ukrainian meeting containing `перенесли реліз на п'ятницю`
- **WHEN** the user runs `mnv find "п'ятницю"` and `mnv find "РЕЛІЗ"`
- **THEN** both return that window first

### Requirement: SEM-003 Hybrid ranking
`mnv find "<query>"` SHALL, per collection, take the top 50 items by BM25 and the top 50 by dot product with the query vector (SEM-001), and fuse them by reciprocal rank fusion: `score = sum of 1 / (60 + rank)` over the two lists (rank from 1; a missing item adds nothing). Results of several collections SHALL be merged by fused score, ties by collection name, then id.

#### Scenario: Fusion arithmetic
- **GIVEN** an item ranked 1st by BM25 and 3rd by vector, and another ranked 2nd by both
- **WHEN** they are fused
- **THEN** the first scores `1/61 + 1/63`, the second `2/62`, and the first ranks higher

### Requirement: SEM-004 Find command
`mnv find` SHALL accept `--collection NAME` (repeatable; default all in `--index-dir`, default `index`), `--type utterance|window|segment|meeting|decision|commitment|quote` (repeatable; default `window`; the last three exist after enrichment), `--speaker`, `--from DATE`, `--to DATE`, `--limit N` (1 to 50, default 10) and `--include-duplicates`. Filters SHALL apply before ranking.

#### Scenario: Result lines
- **GIVEN** any result of `mnv find`
- **WHEN** it is printed
- **THEN** it shows collection, type, id, score with 4 decimals, meeting title, date, time as `hh:mm:ss` (or `--:--:--` when unknown), speakers and the first 200 characters of the text

#### Scenario: One collection
- **GIVEN** stores for `eng` and `finance`
- **WHEN** the user runs `mnv find "budget" --collection finance`
- **THEN** every result's collection is `finance`

#### Scenario: Date filter
- **GIVEN** a store with meetings on 2026-11-03 and 2026-11-17
- **WHEN** the user runs `mnv find "status" --from 2026-11-10`
- **THEN** every result's date is 2026-11-10 or later

#### Scenario: Duplicates hidden
- **GIVEN** two linked duplicate meetings in one collection
- **WHEN** a query matches text in both
- **THEN** only the primary's items are returned, and with `--include-duplicates` both are

#### Scenario: A bad limit
- **WHEN** the user runs `mnv find "x" --limit 0`
- **THEN** a usage error is printed to standard error and the exit code is not 0
