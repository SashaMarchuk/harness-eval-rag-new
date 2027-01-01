# translation Specification

## Purpose
Define language modes, translation at ingest and query time, and comparisons of retrieval quality.

## Requirements

### Requirement: TRN-001 Translate role
The `translate` model role SHALL take `type: local` (default), any OpenAI-compatible type or preset, or `command`, with the chat role keys of CFG-004 and CFG-007, and return English text for a text and its source language. A reply that is empty, or longer than five times the input plus 200 characters, SHALL be an error for that utterance. `mnv ingest` SHALL accept `--replay DIR` and `--record DIR` for translations, as EVAL-007 does for evaluations.

#### Scenario: Replayed translations
- **GIVEN** a replay folder with recorded translations and `models.translate` pointing at a provider
- **WHEN** `mnv ingest --replay DIR` runs in english mode
- **THEN** no request leaves the machine and the stored English texts equal the recorded ones

#### Scenario: Bad reply
- **GIVEN** a fake translator that returns an empty string for one utterance
- **WHEN** ingest runs in english mode
- **THEN** that utterance keeps its original text, and the ingest summary counts one failed translation

### Requirement: TRN-002 Local translator choice
`uv run python bench/translation.py` SHALL compare at least three free local translation models that run on CPU and allow commercial use, as design D3 states, and write `bench/results/translation/*.json`; `docs/audit/translation.md` SHALL show the table and the choice. The `local` type SHALL use the chosen model at a pinned revision.

#### Scenario: Choice follows the results
- **WHEN** a test reads the committed result files
- **THEN** applying the D3 rule to them selects the model and revision that the document names and that the `local` type pins

#### Scenario: Protected tokens
- **GIVEN** the project's sentences with names, amounts, dates and code tokens under `tests/eval/translation/`
- **WHEN** the result file of the chosen model is read
- **THEN** it records at least 95% of those tokens unchanged

### Requirement: TRN-003 English mode at ingest
English ingest SHALL classify each meeting independently and apply design D4 in order. It SHALL store the assigned language and both texts. Windows and vectors SHALL use the English text. The keyword index SHALL hold both texts. The summary SHALL count short non-English utterances once in one total, remaining unsupported utterances by language and failed translations separately.

#### Scenario: Grouped ingest
- **GIVEN** changed meetings in English mode
- **WHEN** `mnv ingest` runs
- **THEN** it reads, stores and releases groups of at most 32 meetings
- **AND** the local adapter sorts each group's pieces by length, translates in batches of at most 32 and restores original order

#### Scenario: Multilingual ingest
- **WHEN** `mnv ingest` runs in multilingual mode
- **THEN** it reads, stores and releases one transcript at a time

#### Scenario: Collection build
- **WHEN** `mnv build` runs in English mode
- **THEN** it uses the same translation batching with its existing transcript lifetime

#### Scenario: Original kept and searchable
- **GIVEN** a Spanish SRT meeting and recorded translations
- **WHEN** it is ingested in english mode
- **THEN** `mnv show` prints each Spanish original with its speaker and time and, on the next line indented by two spaces, the English text; and a keyword search for an exact Spanish phrase finds its utterance

#### Scenario: Short and English utterances
- **GIVEN** a meeting with an English utterance, the utterance `ok` and a two-word name
- **WHEN** it is ingested in english mode
- **THEN** the translator is not called for any of them

### Requirement: TRN-004 Question translation
In english mode, every search entry point (`find`, `semantic`, `ask`, `POST /api/ask`, the MCP search tool and the web page) SHALL translate a question that design D4 marks as non-English before search, and show the question as asked and as translated. `mnv find` SHALL gain `--json`.

#### Scenario: Ukrainian question
- **GIVEN** a store in english mode and a recorded translation of a Ukrainian question
- **WHEN** `mnv find --json` runs with that question
- **THEN** the search uses the English question and the JSON output holds both forms

#### Scenario: Question length
- **WHEN** a supported non-English question has 1,000 characters
- **THEN** the configured translator receives it
- **AND** at 1,001 characters search uses the original, reports `not translated` and calls no translator
- **AND** this limit does not apply to imports

#### Scenario: MCP query length
- **WHEN** MCP `search` receives a query of 4,000 characters
- **THEN** it accepts the query
- **AND** at 4,001 characters it rejects the query with an `invalid:` message

#### Scenario: Concurrent local translation
- **WHEN** parallel calls first use the local model
- **THEN** one lock covers loading and each batch, the model loads once and only one batch runs at a time
- **AND** a request waiting for the lock stops waiting at its deadline and reports `timeout`

#### Scenario: Request budget
- **WHEN** a request needs local translation
- **THEN** it checks its budget before loading and before each piece
- **AND** after the budget expires it starts no further piece and reports `timeout`

#### Scenario: Server weights
- **WHEN** a request to `mnv server` needs the local translator
- **THEN** it uses only cached weights and never downloads them
- **AND** without the weights it searches the original question and reports `not translated`

### Requirement: TRN-005 Store mode
A store SHALL record its language mode. Without a recorded mode it SHALL count as `multilingual`. Without an explicit setting each read and write SHALL use the store's mode. A mismatch with an explicit setting SHALL produce one ONB-003 error naming both modes and the rebuild command.

#### Scenario: Existing stores
- **WHEN** the user searches or extends a multilingual store with no mode set
- **THEN** the store stays multilingual, including when its mode is missing from metadata

#### Scenario: Mixed collections
- **WHEN** build runs with no mode set across existing and new collections
- **THEN** existing stores keep their modes and new stores use English

#### Scenario: Mode mismatch
- **GIVEN** a store built in multilingual mode and `language.mode: english`
- **WHEN** `mnv find` runs
- **THEN** stderr is one line naming both modes and the rebuild command, and the exit code is 1

### Requirement: TRN-006 Modes measured, English by default
New stores SHALL default to `english`. Both modes SHALL be measured on BEN-001 and BEN-007 with cached weights as in D5. Record results in `docs/audit/language-modes.json` and `.md`. CI SHALL use recorded translations and `hash` and fail when either mode's recall@5 drops more than 0.02 below its recorded baseline.

#### Scenario: Default
- **WHEN** a new store is created without `language.mode`
- **THEN** the mode is `english`, and the README states it and how to switch

#### Scenario: Missing local package
- **WHEN** ingest or build needs local translation without the extra and no mode is set
- **THEN** it succeeds with original text, marks meetings untranslated and warns once with the utterance count and the command that adds the extra: `uv sync --extra translate` in a checkout, `uv tool install` with the extra for an installed tool
- **AND** the next run retries after installation

#### Scenario: Explicit English
- **WHEN** local translation needs the missing extra and English is set explicitly
- **THEN** ingest or build fails with the install hint

#### Scenario: No translation needed
- **WHEN** demo runs or only English text is imported
- **THEN** no translation warning appears

#### Scenario: Download failure
- **WHEN** the installed translator cannot download its model
- **THEN** the ordinary translation failure path applies

#### Scenario: Doctor
- **WHEN** doctor runs
- **THEN** it shows the effective mode, whether set or defaulted, and translate package status

#### Scenario: Evaluation
- **WHEN** retrieval or answer evaluation searches an English store
- **THEN** it uses the configured translate role and sends the same query as find
- **AND** the report names the provider

#### Scenario: Measurement
- **WHEN** both modes are measured
- **THEN** the reports include the paired gain and interval overall for English questions, by tag and separately by other language
- **AND** an overall English lower bound below -0.02 is flagged in the first paragraph without changing the default

#### Scenario: Regression
- **WHEN** replay recall@5 drops more than 0.02 below its recorded hash baseline in either mode
- **THEN** CI fails

### Requirement: TRN-007 Resumable translation
Ingest SHALL use one store transaction across groups and roll it back on error. It SHALL cache completed translations after each batch outside that transaction by text hash, source language, model, revision and local adapter version. Re-ingest SHALL retry failures and reconsider meetings stored under the old rule.

#### Scenario: Progress across groups
- **GIVEN** utterances selected for translation, including cache hits
- **WHEN** an utterance's last piece finishes
- **THEN** it counts once toward the total done across all groups
- **AND** each multiple of 100 reached or crossed triggers one progress line, at most once per batch
- **AND** the line shows the total done, the utterances left to translate in the current group and the changed files left after that group

#### Scenario: Previous detection rule
- **GIVEN** an unchanged source stored under the previous detection rule
- **WHEN** ingest runs again
- **THEN** it applies D4 again and reuses only compatible cached translations

#### Scenario: Interrupted ingest
- **GIVEN** a fake translator that stops the process after 50 of 120 utterances
- **WHEN** ingest runs again
- **THEN** only the remaining 70 utterances are sent to the translator
- **AND** progress reports `Translated 100 utterances, 20 left, 0 files left`

### Requirement: TRN-008 Both texts in results
In english mode, hits of `find`, `ask`, the HTTP API, the MCP search and get tools and the web page SHALL carry `text_original` and `language` besides `text`; `mnv show` SHALL print as TRN-003 states. This extends SEM-005, MCP-008, MCP-009 and STO-001; the closeout folds it into their text.

#### Scenario: MCP hit
- **GIVEN** an english-mode store with a translated Spanish utterance
- **WHEN** the MCP search tool returns it
- **THEN** the hit holds `text` in English, `text_original` in Spanish and `language: es`
