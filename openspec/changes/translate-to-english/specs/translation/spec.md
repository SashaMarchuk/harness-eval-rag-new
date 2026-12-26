## ADDED Requirements

### Requirement: TRN-001 Translate role
The `translate` model role SHALL take `type: local` (default), any OpenAI-compatible type or preset, or `command`, with the chat role keys of CFG-004 and CFG-007. It SHALL take a text and its source language and return English text. A reply that is empty or longer than five times the input SHALL be an error for that utterance, which then keeps its original text and is counted.

#### Scenario: Replayed translations
- **GIVEN** a replay folder with recorded translations and `models.translate` pointing at a provider
- **WHEN** ingest runs with `--replay DIR`
- **THEN** no request leaves the machine and the stored English texts equal the recorded ones

#### Scenario: Bad reply
- **GIVEN** a fake translator that returns an empty string for one utterance
- **WHEN** ingest runs in english mode
- **THEN** that utterance keeps its original text as `text`, and the ingest summary counts one failed translation

### Requirement: TRN-002 Local translator choice
`docs/audit/translation.md` SHALL compare at least three free local translation models that run on CPU and allow commercial use, on a synthetic parallel set under `tests/eval/translation/` with at least 300 sentences in each of Spanish, French, German and Ukrainian, reporting chrF, the share of names, numbers and code tokens kept, seconds per 1,000 words and download size. The `local` type SHALL use the winner at a pinned revision.

#### Scenario: Recorded choice
- **WHEN** the document is read
- **THEN** it names the pinned model and revision, its licence, the table for every candidate and the reason for the choice

#### Scenario: Names and numbers survive
- **GIVEN** the parallel set's sentences with names, amounts, dates and code tokens
- **WHEN** the pinned model translates them in a manual run with cached weights
- **THEN** at least 95% of those tokens appear unchanged in the English text, as recorded in the document

### Requirement: TRN-003 English mode at ingest
With `language.mode: english`, ingest SHALL detect each utterance's language, translate non-English utterances (design D4), and store the original text, the English text and the language. Windows, keyword search and vectors SHALL use the English text. Results of `find`, `ask`, `show` and the MCP tools SHALL include the original text and, when it differs, the English text.

#### Scenario: Original kept
- **GIVEN** a Spanish SRT meeting and recorded translations
- **WHEN** it is ingested in english mode and `mnv show` prints it
- **THEN** each line shows the Spanish original with its speaker and time, and the English text under it

#### Scenario: English not translated
- **GIVEN** an English meeting
- **WHEN** it is ingested in english mode
- **THEN** the translator is not called

### Requirement: TRN-004 Question translation
In english mode, a question detected as non-English with confidence SHALL be translated with the `translate` role before search, and the results SHALL show the question as asked and as translated.

#### Scenario: Ukrainian question
- **GIVEN** a store in english mode and a recorded translation of a Ukrainian question
- **WHEN** `mnv find` runs with that question
- **THEN** the search uses the English question and the JSON output holds both forms

### Requirement: TRN-005 Store mode
A store SHALL record its language mode. Search, ask and ingest into a store built in the other mode SHALL be refused with one ONB-003 error naming both modes and the rebuild command.

#### Scenario: Mode mismatch
- **GIVEN** a store built in multilingual mode and `language.mode: english`
- **WHEN** `mnv find` runs
- **THEN** stderr is one line naming both modes and the rebuild command, and the exit code is 1

### Requirement: TRN-006 Default mode by measurement
Both modes SHALL be measured on the BEN-001 and BEN-007 questions with cached weights and recorded in `docs/audit/language-modes.md`, per tag; `language.mode` SHALL default to the mode chosen by design D5, and CI SHALL keep floors for both modes with recorded translations.

#### Scenario: Decision recorded
- **WHEN** the document is read
- **THEN** it holds both modes' numbers per tag, the D5 computation and the chosen default, and the README states the default and how to switch
