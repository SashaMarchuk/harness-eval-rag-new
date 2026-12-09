## ADDED Requirements

### Requirement: CFG-001 Configuration file
The system SHALL read its configuration from `--config FILE`, else the file named by `MNV_CONFIG`, else `mnv.yaml` in the working directory, else built-in defaults. A scalar at path `a.b.c` SHALL be overridable by the environment variable `MNV_A__B__C`, which wins over the file.

#### Scenario: Lookup order
- **GIVEN** both `MNV_CONFIG=other.yaml` and a `mnv.yaml` in the working directory
- **WHEN** the configuration is loaded without `--config`
- **THEN** `other.yaml` is used

#### Scenario: An environment variable overrides the file
- **GIVEN** a config file with `models.summarize.model: small` and `MNV_MODELS__SUMMARIZE__MODEL=large`
- **WHEN** the configuration is loaded
- **THEN** the `summarize` model is `large`

### Requirement: CFG-002 Model roles
The section `models` SHALL assign one provider to each role: `embed`, `summarize`, `answer`, `judge`, `rerank`, `classify`. A role that is missing or `off` SHALL turn its features off. The default `embed` provider SHALL be `model2vec`; the other roles SHALL default to `off`. A command that needs a role that is off SHALL fail with one error line naming the role and the command, and exit code 1.

#### Scenario: Defaults
- **GIVEN** no configuration file
- **WHEN** the user runs `mnv config check`
- **THEN** it prints `embed: model2vec` and `off` for the other five roles, and the exit code is 0

#### Scenario: A feature needs a role that is off
- **GIVEN** the `summarize` role is `off`
- **WHEN** a command that needs it runs
- **THEN** one error line names `summarize` and the command, and the exit code is 1

### Requirement: CFG-003 Secrets
Secrets SHALL be read only from environment variables named in configuration fields ending in `_env`. A secret value SHALL NOT be written to any output, log, error message, store or file. `mnv config check` SHALL print the names, never the values, of the variables each role needs, and SHALL exit with code 1 when one is unset.

#### Scenario: A secret never appears
- **GIVEN** `models.answer.api_key_env: TEST_KEY`, `TEST_KEY=sk-test-123456`, and a fake server that answers HTTP 401
- **WHEN** `mnv config check` runs and an `answer` call fails
- **THEN** `sk-test-123456` appears in no output, error, log, store or file written by the run

#### Scenario: A missing secret
- **GIVEN** `models.answer.api_key_env: MISSING_KEY` and `MISSING_KEY` unset
- **WHEN** the user runs `mnv config check`
- **THEN** one line names `answer` and `MISSING_KEY`, and the exit code is 1

### Requirement: CFG-004 OpenAI-compatible provider
A role with `type: openai` SHALL have `base_url` and `model`, and MAY have `api_key_env`, `timeout_s` (60), `max_concurrency` (4) and `max_retries` (3). Chat roles SHALL call `{base_url}/chat/completions`. HTTP 429, 5xx and timeouts SHALL be retried with exponential backoff up to `max_retries`, honouring `Retry-After`.

#### Scenario: A chat call to a local fake server
- **GIVEN** a fake OpenAI-compatible server started by the test, and a `summarize` role pointing at it
- **WHEN** a summarize call runs
- **THEN** one request reaches `/chat/completions` with the configured model, and the reply is returned

#### Scenario: Rate limited
- **GIVEN** a fake server that answers HTTP 429 with `Retry-After: 1` once, then succeeds
- **WHEN** a call runs with `max_retries: 3`
- **THEN** the call succeeds after at least one second, with two requests

### Requirement: CFG-005 OpenAI-compatible embeddings
An `embed` role with `type: openai` SHALL call `{base_url}/embeddings` with `encoding_format: "float"`, SHALL send `dimensions` only when set, SHALL prepend `query_prefix` to queries and `document_prefix` to stored texts when set, and SHALL learn the dimension by embedding the fixed string `dimension probe` once.

#### Scenario: No dimensions field by default
- **GIVEN** an `embed` role pointing at a fake server that returns 1024 values per vector
- **WHEN** two texts are embedded
- **THEN** the request has `"encoding_format": "float"` and no `dimensions`, and two vectors of 1024 values are returned

#### Scenario: Prefixes
- **GIVEN** `query_prefix: "query: "` and `document_prefix: "passage: "`
- **WHEN** a stored text `hello` and a query `hi` are embedded
- **THEN** the fake server receives `passage: hello` and `query: hi`

### Requirement: CFG-006 JSON replies
A role that returns JSON SHALL accept `json_mode: auto|schema|object|prompt` (default `auto`). `auto` SHALL try a `json_schema` response format, on HTTP 400 fall back to `json_object`, then to the schema in the prompt, and keep the working mode for the process. Every reply SHALL be validated against the role's JSON Schema; an invalid one SHALL be retried once with the error, then fail only that item.

#### Scenario: Fallback
- **GIVEN** a fake server that answers HTTP 400 to `json_schema` and accepts `json_object`
- **WHEN** two calls run with `json_mode: auto`
- **THEN** the first sends `json_schema`, then `json_object`, and succeeds; the second sends only `json_object`

#### Scenario: An invalid reply is retried once
- **GIVEN** a fake server whose first reply fails the schema and whose second passes
- **WHEN** a JSON call runs
- **THEN** two requests are made, the second prompt holds the validation error, and the call succeeds

### Requirement: CFG-007 Command provider
A role with `type: command` SHALL have `argv` and MAY have `timeout_s` (600) and `max_concurrency` (1). The program SHALL be started without a shell, get the prompt on standard input, and have `{schema_file}`, `{schema}` and `{out_file}` replaced in `argv`. Its JSON SHALL be read from `{out_file}` when named, else standard output, and validated as in CFG-006. `embed` SHALL NOT accept `command`.

#### Scenario: A fake command
- **GIVEN** a `summarize` role whose `argv` runs a test script that reads standard input and writes valid JSON to `{out_file}`
- **WHEN** a summarize call runs
- **THEN** the script receives the prompt on standard input and the call returns the object

#### Scenario: A failing command
- **GIVEN** a command that writes `boom` to standard error and exits with code 3
- **WHEN** a call runs
- **THEN** the call fails with an error holding `boom` and the exit code 3, and at most the last 20 lines of standard error

#### Scenario: No shell
- **GIVEN** an `argv` element `$(touch mnv-shell-test)`
- **WHEN** the command runs in a temporary directory
- **THEN** the element reaches the program literally and no file `mnv-shell-test` exists

#### Scenario: Not for embeddings
- **GIVEN** `models.embed.type: command`
- **WHEN** `mnv config check` runs
- **THEN** one error line says `embed` does not accept `command`, and the exit code is 1

#### Scenario: Documented CLI agents
- **GIVEN** the README
- **WHEN** it is read
- **THEN** it shows `argv` examples for `codex exec` (with `--output-schema {schema_file}` and `-o {out_file}`) and for `claude -p` (with `--output-format json` and `--json-schema {schema}`), marked as needing those tools installed

### Requirement: CFG-008 Classify contract
The `classify` role SHALL take a question and a text and return a probability in [0, 1] that the answer is yes. With `type: openai` it SHALL request `{"p_yes": number}` with the text in a delimited block marked as data, not instructions; with `type: command` the program SHALL get `{"question", "text"}` as JSON on standard input and print `{"p_yes": number}`. A value outside [0, 1] SHALL be a provider error.

#### Scenario: Classify through a command
- **GIVEN** a `classify` script that prints `{"p_yes": 0.8}`
- **WHEN** `classify("Is this about billing?", "We refunded the double charge.")` runs
- **THEN** it returns 0.8 and the script received both strings as JSON

#### Scenario: Out of range
- **GIVEN** a classify script that prints `{"p_yes": 1.7}`
- **WHEN** a classify call runs
- **THEN** the call fails with a provider error

### Requirement: CFG-009 Rerank contract
The `rerank` role SHALL accept `type: rerank_http` with `base_url`, `model`, `api_key_env` and `request_style`. Style `documents` SHALL send `{model, query, documents, top_n}` to `{base_url}/rerank` and read `results[{index, relevance_score}]`; style `texts` SHALL send `{query, texts}` and read `[{index, score}]`. `rerank(query, texts)` SHALL return one score per text in input order.

#### Scenario: Both styles
- **GIVEN** a fake rerank server, once per style, that returns the items in the order c, a, b
- **WHEN** `rerank("q", ["a", "b", "c"])` runs
- **THEN** both styles return three scores aligned with `a`, `b`, `c` as sent
