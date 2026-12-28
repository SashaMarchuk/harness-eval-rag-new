# providers Specification

## Purpose
Configure optional model providers and roles, and define how the tool calls them and reads their replies.

## Requirements

### Requirement: CFG-001 Configuration file
The system SHALL read its configuration from `--config FILE`, else the file named by `MNV_CONFIG`, else `mnv.yaml` in the working directory, else built-in defaults. A scalar at path `a.b.c` SHALL be overridable by the environment variable `MNV_A__B__C`, parsed as a YAML scalar, which wins over the file. An unknown key SHALL be an error that names the key. `MNV_CONFIG` and `MNV_EMBEDDER` are not overrides.

#### Scenario: Lookup order
- **GIVEN** both `MNV_CONFIG=other.yaml` and a `mnv.yaml` in the working directory
- **WHEN** the configuration is loaded without `--config`
- **THEN** `other.yaml` is used

#### Scenario: An environment variable overrides the file
- **GIVEN** a config file with `models.summarize.model: small` and `MNV_MODELS__SUMMARIZE__MODEL=large`
- **WHEN** the configuration is loaded
- **THEN** the `summarize` model is `large`

#### Scenario: Types and typos
- **GIVEN** a `summarize` role with `type: openai`, `MNV_MODELS__SUMMARIZE__TIMEOUT_S=30` and, in the file, a key `models.summarize.timout_s`
- **WHEN** the configuration is loaded
- **THEN** loading fails with one error naming `models.summarize.timout_s`; without that key the timeout is the number 30

#### Scenario: One reference table
- **WHEN** the README is read
- **THEN** it lists every configuration key with its default in one table

### Requirement: CFG-002 Model roles
The section `models` SHALL assign one provider to each role: `embed`, `summarize`, `answer`, `judge`, `classify`. A role that is missing or `off` SHALL turn its features off. The default `embed` provider SHALL be `model2vec`; the other roles SHALL default to `off`. A command that needs a role that is off SHALL fail with one error line naming the role and the command, and exit code 1.

#### Scenario: Defaults
- **GIVEN** no configuration file
- **WHEN** the user runs `mnv config check`
- **THEN** it prints `embed: model2vec` and `off` for the other four roles, and the exit code is 0

### Requirement: CFG-003 Secrets
Secrets SHALL be read only from environment variables named in configuration fields ending in `_env`. A secret value SHALL NOT be written to any output, log, error message, store or file. `mnv config check` SHALL print the names, never the values, of the variables each role needs, and SHALL exit with code 1 when one is unset.

#### Scenario: A secret never appears
- **GIVEN** `models.answer.api_key_env: TEST_KEY` and `TEST_KEY=sk-test-123456`
- **WHEN** `mnv config check` runs
- **THEN** `sk-test-123456` appears in no output or file written by the run

#### Scenario: A missing secret
- **GIVEN** `models.answer.api_key_env: MISSING_KEY` and `MISSING_KEY` unset
- **WHEN** the user runs `mnv config check`
- **THEN** one line names `answer` and `MISSING_KEY`, and the exit code is 1

### Requirement: CFG-004 OpenAI-compatible provider
A role with `type: openai` SHALL have `base_url` and `model`, and MAY have `api_key_env`, `timeout_s` (60), `max_concurrency` (4) and `max_retries` (3). Chat roles SHALL call `{base_url}/chat/completions`. HTTP 429, 5xx and timeouts SHALL be retried with exponential backoff from 1 second, doubling, up to `max_retries`, honouring `Retry-After` up to 60 seconds.

#### Scenario: A chat call to a local fake server
- **GIVEN** a fake OpenAI-compatible server started by the test, and a `summarize` role pointing at it
- **WHEN** a summarize call runs
- **THEN** one request reaches `/chat/completions` with the configured model, and the reply is returned

#### Scenario: A failed call does not leak the key
- **GIVEN** `api_key_env: TEST_KEY`, `TEST_KEY=sk-test-123456` and a fake server that answers HTTP 401
- **WHEN** a call fails
- **THEN** `sk-test-123456` appears in no error, log or file

#### Scenario: Rate limited
- **GIVEN** a fake server that answers HTTP 429 with `Retry-After: 1` once, then succeeds
- **WHEN** a call runs with `max_retries: 3`
- **THEN** the call succeeds after at least one second, with two requests

### Requirement: CFG-005 OpenAI-compatible embeddings
An `embed` role with `type: openai` SHALL call `{base_url}/embeddings` with `encoding_format: "float"` and at most `batch_size` (32) texts per request, SHALL send `dimensions` only when set, SHALL prepend `query_prefix` and `document_prefix` when set, SHALL cut a text longer than `max_input_chars` (4,000) at a word boundary and count the cut, and SHALL learn the dimension by embedding `dimension probe` once.

#### Scenario: Batches and no dimensions field
- **GIVEN** an `embed` role pointing at a fake server that returns 1024 values per vector
- **WHEN** 70 texts are embedded
- **THEN** besides the one probe request, 3 requests carry 32, 32 and 6 texts, each with `"encoding_format": "float"` and no `dimensions`, and 70 vectors of 1024 values are returned

#### Scenario: Prefixes
- **GIVEN** `query_prefix: "query: "` and `document_prefix: "passage: "`
- **WHEN** a stored text `hello` and a query `hi` are embedded
- **THEN** the fake server receives `passage: hello` and `query: hi`

#### Scenario: A long text
- **GIVEN** a text of 5,000 characters
- **WHEN** it is embedded
- **THEN** the server receives at most 4,000 characters ending at a word boundary, and the run report counts one cut text

### Requirement: CFG-006 JSON replies
A role that returns JSON SHALL accept `json_mode: auto|prompt` (default `auto`). `auto` SHALL send a `json_schema` response format, on HTTP 400 fall back to `json_object`, then to `prompt` (the schema in the prompt, no response format), and keep the working mode for the process. Every reply SHALL be checked against the role's JSON Schema and its own checks; an invalid one SHALL be retried once with the error, then fail only that item.

#### Scenario: Fallback
- **GIVEN** a fake server that answers HTTP 400 to `json_schema` and accepts `json_object`
- **WHEN** two calls run with `json_mode: auto`
- **THEN** the first sends `json_schema`, then `json_object`, and succeeds; the second sends only `json_object`

#### Scenario: An invalid reply is retried once
- **GIVEN** a fake server whose first reply fails the schema and whose second passes
- **WHEN** a JSON call runs
- **THEN** two requests are made, the second prompt holds the validation error, and the call succeeds

### Requirement: CFG-007 Command provider
A chat role with `type: command` SHALL have `argv` and MAY have `timeout_s` (600), `max_concurrency` (1) and `output_field` (a dotted path inside the printed JSON). The program SHALL be started without a shell, get the prompt on standard input, and have `{schema_file}`, `{schema}` and `{out_file}` replaced in `argv`. Its JSON SHALL be read from `{out_file}` when named, else standard output, then validated as CFG-006. `embed` SHALL NOT accept `command`.

#### Scenario: A fake command
- **GIVEN** a `summarize` role whose `argv` runs a test script that reads standard input and writes valid JSON to `{out_file}`
- **WHEN** a summarize call runs
- **THEN** the script receives the prompt on standard input and the call returns the object

#### Scenario: A wrapped reply
- **GIVEN** a test script that prints `{"type": "result", "structured_output": {"p_yes": 0.4}}` and `output_field: structured_output`
- **WHEN** a classify call runs
- **THEN** it returns 0.4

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
- **WHEN** the README is read
- **THEN** it shows `argv` examples for `codex exec` (with `--output-schema {schema_file}` and `-o {out_file}`) and for `claude -p` (with `--output-format json`, `--json-schema {schema}` and `output_field: structured_output`), marked as needing those tools installed

### Requirement: CFG-008 Classify contract
The `classify` role SHALL take a question and a text and return a probability in [0, 1] that the answer is yes. It SHALL be called as any chat role, with the question and the text in a prompt that puts the text in a delimited block marked as data, not instructions, and the reply schema `{"p_yes": number}`. A value outside [0, 1] SHALL be a provider error.

#### Scenario: Classify through a command
- **GIVEN** a `classify` script that prints `{"p_yes": 0.8}`
- **WHEN** `classify("Is this about billing?", "We refunded the double charge.")` runs
- **THEN** it returns 0.8, and the prompt the script received holds both strings with the text inside the data block

#### Scenario: Out of range
- **GIVEN** a classify script that prints `{"p_yes": 1.7}`
- **WHEN** a classify call runs
- **THEN** the call fails with a provider error

### Requirement: CFG-009 Judge contract
The `judge` role SHALL take a rubric (`supported`, `expressed` or `correct`), a statement and one or more texts, and return `{"verdict": 0 | 0.5 | 1, "reason": string}`, called as any chat role with the texts in a delimited data block. The rubric wording SHALL be fixed in the code and versioned.

#### Scenario: A verdict
- **GIVEN** a fake `judge` command that returns `{"verdict": 1, "reason": "stated at 00:01:02"}`
- **WHEN** `judge("supported", "The link lasts 24 hours.", ["The link is valid for 24 hours."])` runs
- **THEN** it returns verdict 1 and the reason

#### Scenario: A bad verdict
- **GIVEN** a judge reply `{"verdict": 0.7, "reason": "x"}`
- **WHEN** it is checked
- **THEN** it is retried once as CFG-006 states

### Requirement: CFG-010 Provider presets
A role MAY set `type` to a preset: `ollama`, `lmstudio`, `vllm`, `llamacpp`, `openrouter`, `gemini` or `anthropic`. A preset SHALL behave as `type: openai` with a default `base_url` and `api_key_env` from the provider's public documentation; both are overridable and every `openai` key is accepted. A preset without embeddings SHALL be refused for the `embed` role.

#### Scenario: README table
- **WHEN** the README is read
- **THEN** it lists each preset with its defaults, its documentation link and whether it was tested against the real service

#### Scenario: Defaults
- **GIVEN** a `summarize` role with only `type: ollama` and `model: llama3.2`
- **WHEN** the configuration is loaded
- **THEN** its base URL is the Ollama default from the README table and no key is required

#### Scenario: Recorded contract
- **GIVEN** for each preset a request and response fixture copied from the provider's public API reference, with its source link in the fixture
- **WHEN** a chat call (and for embedding presets an embed call) runs against a local server that replays the fixture
- **THEN** the request path, headers apart from the key, and body fields match the fixture, and the reply is parsed

#### Scenario: Embed role refused
- **GIVEN** an `embed` role with `type: anthropic`
- **WHEN** the configuration is loaded
- **THEN** loading fails with one error naming `anthropic` and the `embed` role
