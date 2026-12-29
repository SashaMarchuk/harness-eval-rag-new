# embeddings Specification

## Purpose
Encode transcript and query text in a shared vector space for local retrieval and reproducible tests.

## Requirements

### Requirement: EMB-001 Embedders
The system SHALL provide three embedders: `model2vec` (the default), `hash` and `openai` (the `embed` role of CFG-002). Each SHALL have a name and a dimension, and SHALL turn a list of texts into float32 vectors of unit length, one per text (an `openai` vector SHALL be scaled to unit length when the server does not return one). An empty text, or one without tokens for `hash` and `model2vec`, SHALL give the zero vector without a provider call.

#### Scenario: Embedder dimensions and names
- **GIVEN** a supported embedder
- **WHEN** its name and dimension are read
- **THEN** `model2vec` and `hash` SHALL have dimension 256
- **AND** `openai` SHALL have the probed dimension (CFG-005) and the name `openai:<model>:<dimension>`

#### Scenario: Ingest embedder selection
- **WHEN** the user runs `mnv ingest`
- **THEN** the command SHALL choose the embedder with `--embedder model2vec|hash|openai`, else the environment variable `MNV_EMBEDDER`, else the `embed` role of the configuration (CFG-001)
- **AND** the option wins

#### Scenario: Query embedder selection
- **WHEN** a query runs against a store
- **THEN** it uses the store's embedder (SEM-001), including its query prefix

#### Scenario: The model2vec embedder is pinned
- **GIVEN** the `model2vec` embedder
- **WHEN** it loads
- **THEN** the backend accepts exactly two pinned models, `model2vec:minishlab/potion-base-8M@bf8b056651a2c21b8d2565580b8569da283cab23` (default of english mode) and `model2vec:minishlab/potion-multilingual-128M@73908c3438cf03b6a01bcb9611d62b23d0726f08` (default of multilingual mode), both with 256 dimensions
- **AND** it loads the files of exactly that revision with `huggingface_hub.snapshot_download`, then calls `model2vec.StaticModel.from_pretrained(<local path>, force_download=False)`
- **AND** a store records the full identity and is searched only with that model

#### Scenario: Existing multilingual store
- **GIVEN** a multilingual store recording `model2vec:minishlab/potion-base-8M@bf8b056651a2c21b8d2565580b8569da283cab23`
- **WHEN** the default changes
- **THEN** its identity stays valid, it keeps its model and nothing is rebuilt

#### Scenario: The hash embedder rule
- **GIVEN** the `hash` embedder, named `hash-256-v1`
- **WHEN** it embeds a text
- **THEN** the tokens are `mnv.index.tokenize(text)` without the stop words `a an and are as at be by do for from has have i if in is it its of on or so that the then this to was we were what when with you`; for each token, `h = sha256(token as UTF-8)`, the position is `int.from_bytes(h[0:4], "big") % 256`, and the value there gets `+1` when `h[4] & 1` is 1, else `-1`; the vector is then scaled to unit length

#### Scenario: The hash embedder is deterministic
- **GIVEN** the `hash` embedder
- **WHEN** it embeds `"Billing bug: customers were charged twice"` in two separate processes
- **THEN** both vectors are equal element by element, have 256 values and unit length

#### Scenario: Stop words only
- **GIVEN** the `hash` embedder
- **WHEN** it embeds `"the and of"`
- **THEN** the vector is all zeros

#### Scenario: The hash embedder reads any script
- **GIVEN** the `hash` embedder
- **WHEN** it embeds `"Рішення про реліз"`
- **THEN** the vector is not all zeros

#### Scenario: An OpenAI-compatible embedder
- **GIVEN** a fake embeddings server that returns vectors of length 1024, and the `embed` role pointing at it with `model: fake-embed`
- **WHEN** the embedder loads and embeds a text
- **THEN** its name is `openai:fake-embed:1024` and the vector has 1024 values and unit length

#### Scenario: An unknown embedder
- **WHEN** the user runs `mnv ingest data --embedder bert`
- **THEN** a usage error is printed to standard error and the exit code is not 0

### Requirement: EMB-002 Offline tests and a clear model failure
Tests and CI SHALL never download a model. Tests that need the `model2vec` embedder SHALL carry the pytest marker `model`, and `uv run pytest` SHALL NOT run them unless `-m model` is given. When the model cannot be loaded, the command SHALL print one line to standard error that names the model, and exit with code 1. It SHALL NOT fall back to another embedder.

#### Scenario: The test suite needs no network
- **GIVEN** a machine with no network access and an empty Hugging Face cache
- **WHEN** `uv run pytest` runs
- **THEN** every test passes, and no test loads the `model2vec` embedder

#### Scenario: The model cannot be loaded
- **GIVEN** `HF_HUB_OFFLINE=1` and `HF_HOME` set to a new empty folder, so no copy of the model is cached
- **WHEN** the user runs `mnv ingest data --embedder model2vec`
- **THEN** one line on standard error names `minishlab/potion-base-8M`, the exit code is 1 and no store file is created

#### Scenario: The real model ranks a paraphrase higher
- **GIVEN** the `model2vec` embedder, in a test marked `model`
- **WHEN** it embeds `"customers were charged twice"`, `"billing bug refund"` and `"hiring a designer"`
- **THEN** the cosine of the first two is higher than the cosine of the first and the third
