# semantic-search Specification

## Purpose
Help users find relevant transcript passages and meetings when the query uses different words.

## Requirements

### Requirement: SEM-001 Semantic search across layers
The system SHALL provide `mnv semantic "<query>" [--layer utterance|segment|meeting|all] [--limit N] [--store DIR]`. It SHALL embed the query with the embedder named in the store's `store_info`, score each item of the chosen layers by the dot product with the query vector, and print the best `N` items, ties ordered by id. Defaults: layer `all` (utterance, segment and meeting; windows are searched with `mnv find`), `N` 5. `N` SHALL be a whole number from 1 to 20.

#### Scenario: Result lines
- **GIVEN** a store built by `mnv ingest data`
- **WHEN** `mnv semantic` prints results
- **THEN** each line shows the rank, the layer, the id, the score with 3 decimals, the time as `hh:mm:ss` (`00:00:00` for a meeting), the speaker (utterance), the speakers (segment) or the title (meeting), and the first 160 characters of the text

#### Scenario: A question finds the batch job line
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** the user runs `mnv semantic "batch job opened a connection per row" --layer utterance --limit 1`
- **THEN** exactly one result is printed, with id `2026-11-17-incident-retro#u0002`

#### Scenario: Meetings only
- **GIVEN** a store built by `mnv ingest data` with the `hash` embedder
- **WHEN** the user runs `mnv semantic "status page" --layer meeting`
- **THEN** 3 results are printed, every one is a meeting id, and the first is `2026-11-17-incident-retro`

#### Scenario: The store's embedder is used
- **GIVEN** a store built with the `hash` embedder and `MNV_EMBEDDER=model2vec` in the environment
- **WHEN** the user runs `mnv semantic "billing"`
- **THEN** the query is embedded with `hash-256-v1` and no model is loaded

#### Scenario: No store
- **GIVEN** no `index/layers.duckdb`
- **WHEN** the user runs `mnv semantic "billing"`
- **THEN** one error line tells the user to run `mnv ingest` first and the exit code is 1

#### Scenario: Bad arguments
- **WHEN** the user runs `mnv semantic "billing" --limit 0`, `--limit 21`, `--limit abc`, `--layer words`, or `mnv semantic "  "`
- **THEN** a usage error is printed to standard error, no results are printed and the exit code is not 0

#### Scenario: No windows
- **GIVEN** a format-2 store
- **WHEN** the user runs `mnv semantic "status"`
- **THEN** no result is a window

### Requirement: SEM-002 Keyword index for any script
Each store SHALL keep a keyword table `terms(item_type, item_id, term, tf)` and per-type document lengths, built from `mnv.index.tokenize` of each item's keyword text (window: header and text; utterance and segment: text; meeting: title and summary; extracted items, when present: text), lower-cased with accents removed (NFKD, combining marks dropped). Ranking SHALL be BM25 with `k1 = 1.5` and `b = 0.75`, computed at query time. No DuckDB extension SHALL be loaded.

#### Scenario: Cyrillic keywords
- **GIVEN** a store built with the `hash` embedder from a synthetic Ukrainian meeting containing `перенесли реліз на п'ятницю`
- **WHEN** the user runs `mnv find "п'ятницю" --store <that store>` and `mnv find "РЕЛІЗ" --store <that store>`
- **THEN** both return that window first

#### Scenario: Offline and locked
- **GIVEN** a store opened read-only with `enable_external_access` false
- **WHEN** a keyword search runs
- **THEN** it succeeds, and no extension is installed or loaded

#### Scenario: Accents fold the same way
- **GIVEN** a window containing `Йосип`
- **WHEN** the user runs `mnv find "йосип" --store <that store>`
- **THEN** it returns that window, because index and query fold the same way

### Requirement: SEM-003 Hybrid ranking
`mnv find "<query>"` SHALL, per store, take the top 50 items by BM25 and the top 50 by dot product with the query vector (SEM-001) and fuse them as `search.fusion` says: `convex` or `rrf`. The default SHALL be the ranking that the gate of RNK-002 recorded in `docs/audit/ranking.md`. Results of several stores SHALL be merged by fused score, ties by collection name, then id. Each hit SHALL keep its vector score and whether it had a keyword match.

#### Scenario: Convex arithmetic
- **GIVEN** `search.keyword_weight: 0.3`, the BM25 scores of the ranked lists of all searched stores min-max normalised together to [0, 1] and the vector scores likewise, using only scores present in each ranked list and assigning missing scores 0 after scaling
- **WHEN** an item has normalised keyword score 1.0 and vector score 0.5
- **THEN** its fused score is `0.3 * 1.0 + 0.7 * 0.5 = 0.65`

#### Scenario: Language guard
- **GIVEN** an English question and an item whose indexed text is Spanish, both languages known as design D3 states
- **WHEN** convex fusion scores the item, with or without a keyword match
- **THEN** its fused score is its normalised vector score

#### Scenario: Several stores
- **GIVEN** `search.fusion: convex` and two stores in the language of the question, where every item of the second has lower keyword and vector scores than the items of the first
- **WHEN** both are searched
- **THEN** no item of the second store is ranked above an item of the first

#### Scenario: Fusion arithmetic
- **GIVEN** `search.fusion: rrf`, an item ranked 1st by BM25 and 3rd by vector, and another ranked 2nd by both
- **WHEN** they are fused
- **THEN** the first scores `1/61 + 1/63`, the second `2/62`, and the first ranks higher

#### Scenario: Default weight
- **WHEN** the configuration has no `search.keyword_weight`
- **THEN** the weight equals `default_weight` in `docs/audit/fusion-tuning.json` (RNK-001)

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
- **WHEN** the user runs `mnv find "status" --from 2026-11-10 --store <that store>`
- **THEN** every result's date is 2026-11-10 or later

#### Scenario: Duplicates hidden
- **GIVEN** two linked duplicate meetings in one collection
- **WHEN** a query matches text in both
- **THEN** only the primary's items are returned, and with `--include-duplicates` both are

#### Scenario: Extracted items are found
- **GIVEN** a store that holds a decision
- **WHEN** the user runs `mnv find "x" --type decision`
- **THEN** the decision is printed as a result line, and no line says that the store has no items of that type

#### Scenario: Types not built yet
- **GIVEN** a store without extracted items
- **WHEN** the user runs `mnv find "x" --type decision`
- **THEN** no result is printed, and one line says the store has no items of that type

#### Scenario: A bad limit
- **WHEN** the user runs `mnv find "x" --limit 0`
- **THEN** a usage error is printed to standard error and the exit code is not 0

### Requirement: SEM-005 Show a meeting with positions
`mnv show <meeting_id> [--store DIR | --collection NAME]` SHALL print the meeting title and date, then each utterance as `<position> <hh:mm:ss or --:--:--> <speaker or Unknown>: <text>`, so a person can cite utterance positions in gold files (EVAL-003). An unknown id SHALL give one error line and exit code 1.

#### Scenario: Translated display
- **WHEN** the command runs in either language mode
- **THEN** In English mode the line shows the original text. When the English text differs, the command SHALL print it on the next line indented by two spaces. Multilingual mode prints the stored text once.

#### Scenario: The sample meeting
- **GIVEN** a store built from `data/`
- **WHEN** the user runs `mnv show 2026-11-10-product-review --store index`
- **THEN** it prints 9 utterance lines numbered from 1 in order

### Requirement: SEM-006 Cite the matching passage
A search result that covers several utterances (a window or a segment) SHALL cite the utterance in it whose vector is nearest to the query, ties to the earlier one: its speaker, its start time, its position and a snippet that begins with its text. This holds for `mnv find`, `mnv search`, the API, the pages and the MCP search tool. The ranking of the results SHALL stay as SEM-003 states, and `--json` SHALL keep the start time and speakers of the whole item in their own fields.

#### Scenario: Not the greeting
- **GIVEN** the sample data in one store with the default embedder
- **WHEN** the user runs `mnv find "charged twice"`
- **THEN** the first result cites Priya at `00:02:10` with a snippet that begins with `Billing bug`, and not the first utterance of the meeting

#### Scenario: The page opens the right place
- **WHEN** a user opens that result on the page
- **THEN** the meeting view shows the cited utterance marked and in view

#### Scenario: Measured
- **WHEN** the citation check runs on BEN-001 with cached default weights
- **THEN** the cited utterance lies in the relevant passage for at least 60% of the questions whose passage is in the window, and the number is recorded with the 33% of the first utterance in `docs/audit/ranking.md`
