## ADDED Requirements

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
With `language.mode: english`, ingest SHALL detect each utterance's language and translate as design D4 states, and store the original text, the English text and the language. Windows and vectors SHALL use the English text; the keyword index SHALL hold both texts.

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

### Requirement: TRN-005 Store mode
A store SHALL record its language mode; a store without a recorded mode SHALL count as `multilingual`. Every entry point SHALL refuse to search or ingest into a store of the other mode with one ONB-003 error naming both modes and the rebuild command. Several stores searched together SHALL each be searched in their own mode.

#### Scenario: Mode mismatch
- **GIVEN** a store built in multilingual mode and `language.mode: english`
- **WHEN** `mnv find` runs
- **THEN** stderr is one line naming both modes and the rebuild command, and the exit code is 1

### Requirement: TRN-006 Modes measured, English by default
Both modes SHALL be measured on the BEN-001 and BEN-007 questions with cached weights and recorded per tag in `docs/audit/language-modes.json` and `.md` with the D5 computation. `language.mode` SHALL default to `english`. CI SHALL evaluate both modes with recorded translations and the `hash` embedder and fail when `recall@5` drops more than 0.02 below the values recorded in the same file.

#### Scenario: Default
- **WHEN** the configuration has no `language.mode`
- **THEN** the mode is `english`, and the README states it and how to switch

### Requirement: TRN-007 Resumable translation
Translations SHALL be cached by text hash, model and revision outside the store transaction, so an interrupted ingest keeps finished translations, and ingest SHALL print progress every 100 utterances with the count left. Re-ingest SHALL retry utterances whose translation failed.

#### Scenario: Interrupted ingest
- **GIVEN** a fake translator that stops the process after 50 of 120 utterances
- **WHEN** ingest runs again
- **THEN** only the remaining 70 utterances are sent to the translator

### Requirement: TRN-008 Both texts in results
In english mode, hits of `find`, `ask`, the HTTP API, the MCP search and get tools and the web page SHALL carry `text_original` and `language` besides `text`; `mnv show` SHALL print as TRN-003 states. This extends SEM-005, MCP-008, MCP-009 and STO-001; the closeout folds it into their text.

#### Scenario: MCP hit
- **GIVEN** an english-mode store with a translated Spanish utterance
- **WHEN** the MCP search tool returns it
- **THEN** the hit holds `text` in English, `text_original` in Spanish and `language: es`
