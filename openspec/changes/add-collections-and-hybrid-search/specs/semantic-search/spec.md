## ADDED Requirements

### Requirement: SEM-002 Keyword index for any script
Each store SHALL keep a keyword table `terms(item_type, item_id, term, tf)` and per-type document lengths, built from `mnv.index.tokenize` of each item's keyword text (window: header and text; utterance and segment: text; meeting: title and summary; extracted items, when present: text), lower-cased with accents removed (NFKD, combining marks dropped). Ranking SHALL be BM25 with `k1 = 1.5` and `b = 0.75`, computed at query time. No DuckDB extension SHALL be loaded.

#### Scenario: Cyrillic keywords
- **GIVEN** a store built with the `hash` embedder from a synthetic Ukrainian meeting containing `перенесли реліз на п'ятницю`
- **WHEN** the user runs `mnv find "п'ятницю"` and `mnv find "РЕЛІЗ"`
- **THEN** both return that window first

#### Scenario: Offline and locked
- **GIVEN** a store opened read-only with `enable_external_access` false
- **WHEN** a keyword search runs
- **THEN** it succeeds, and no extension is installed or loaded

#### Scenario: Accents fold the same way
- **GIVEN** a window containing `Йосип`
- **WHEN** the user runs `mnv find "йосип"`
- **THEN** it returns that window, because index and query fold the same way

### Requirement: SEM-003 Hybrid ranking
`mnv find "<query>"` SHALL, per store, take the top 50 items by BM25 and the top 50 by dot product with the query vector (SEM-001), and fuse them by reciprocal rank fusion: `score = sum of 1 / (60 + rank)` over the two lists (rank from 1; a missing item adds nothing). Results of several stores SHALL be merged by fused score, ties by collection name, then id. Each hit SHALL also keep its vector score and whether it had a keyword match.

#### Scenario: Fusion arithmetic
- **GIVEN** an item ranked 1st by BM25 and 3rd by vector, and another ranked 2nd by both
- **WHEN** they are fused
- **THEN** the first scores `1/61 + 1/63`, the second `2/62`, and the first ranks higher

### Requirement: SEM-004 Find command
`mnv find` SHALL accept `--store DIR` (one store) or `--collection NAME` (repeatable; default every configured collection in `--index-dir`, default `index`), `--type utterance|window|segment|meeting|decision|commitment|quote` (repeatable; default `window`), `--speaker`, `--from DATE`, `--to DATE`, `--limit N` (1 to 50, default 10) and `--include-duplicates`. Filters SHALL apply before ranking; a date filter SHALL drop meetings without a date.

#### Scenario: Result lines
- **GIVEN** any result of `mnv find`
- **WHEN** it is printed
- **THEN** it shows collection, type, id, score with 4 decimals, meeting title, date, time as `hh:mm:ss` (or `--:--:--` when unknown), speakers and the first 200 characters of the text

#### Scenario: One collection
- **GIVEN** stores for `eng` and `finance`
- **WHEN** the user runs `mnv find "budget" --collection finance`
- **THEN** every result's collection is `finance`

#### Scenario: Date filter
- **GIVEN** a store with meetings on 2026-11-03 and 2026-11-17 and one without a date
- **WHEN** the user runs `mnv find "status" --from 2026-11-10`
- **THEN** every result's date is 2026-11-10 or later

#### Scenario: Duplicates hidden
- **GIVEN** two linked duplicate meetings in one collection
- **WHEN** a query matches text in both
- **THEN** only the primary's items are returned, and with `--include-duplicates` both are

#### Scenario: Types not built yet
- **GIVEN** a store without extracted items
- **WHEN** the user runs `mnv find "x" --type decision`
- **THEN** no result is printed, and one line says the store has no items of that type

#### Scenario: A bad limit
- **WHEN** the user runs `mnv find "x" --limit 0`
- **THEN** a usage error is printed to standard error and the exit code is not 0

### Requirement: SEM-005 Show a meeting with positions
`mnv show <meeting_id> [--store DIR | --collection NAME]` SHALL print the meeting title and date, then each utterance as `<position> <hh:mm:ss or --:--:--> <speaker or Unknown>: <text>`, so a person can cite utterance positions in gold files (EVAL-003). An unknown id SHALL give one error line and exit code 1.

#### Scenario: The sample meeting
- **GIVEN** a store built from `data/`
- **WHEN** the user runs `mnv show 2026-11-10-product-review --store index`
- **THEN** it prints 9 utterance lines numbered from 1 in order
