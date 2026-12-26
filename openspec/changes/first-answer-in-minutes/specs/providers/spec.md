## ADDED Requirements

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
