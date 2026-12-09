# Phase 21 research · Embeddings (ticket #44)

Researched 2026-12-09. Confidence is high for repository contracts and the inspected model loader. The proposed tests have yet to exercise the implementation.

## User Constraints

Use the active OpenSpec change for requirement text. Phase 21 owns EMB-001 and EMB-002. Phase 24 owns the ingest command and store. [VERIFIED: .planning/ROADMAP.md:62-74,116-122, “EMB-001, EMB-002” and “Phase 24: mnv ingest (ticket #47)”]

<canonical_refs>

- openspec/changes/add-layered-embeddings/proposal.md
- openspec/changes/add-layered-embeddings/design.md
- openspec/changes/add-layered-embeddings/tasks.md
- openspec/changes/add-layered-embeddings/specs/embeddings/spec.md
- openspec/changes/add-layered-embeddings/specs/layers/spec.md
- openspec/changes/add-layered-embeddings/specs/semantic-search/spec.md
- openspec/changes/add-layered-embeddings/specs/store/spec.md

</canonical_refs>

## Summary

Build the shared embedder selection and batch interface first. Exercise it with a hash-vector oracle and a local double of the two model-loading calls. Reserve the real encoder for the opt-in test. Carry the command-level assertions into the ingest implementation and track those separately from library-level evidence. [VERIFIED: openspec/changes/add-layered-embeddings/design.md:18-35,59-60, “D2”, “D3”, “D7”]

## Architectural Responsibility Map

| Capability | Owner | Integration point |
|---|---|---|
| Backend selection and identity | Phase 21 library | Accept an optional explicit backend. Read the runtime environment when invoked. Keep backend choice separate from the versioned name stored later. |
| Batch vectors | Phase 21 library | Keep output rows aligned with input order, including empty rows. Share the interface across both implementations. |
| Loading errors | Phase 21 library → Phase 24 CLI | Raise a concise domain error naming the model. The command will translate it into stderr and exit status before opening the store. |
| Test environment | pytest | Apply environment overrides per unmarked test. Keep model imports lazy so collection and ordinary runs do not initialize a client. |

Ownership evidence [VERIFIED: openspec/changes/add-layered-embeddings/design.md:30-35,59-63, “D3”, “D7”, “D8”].

## Project Constraints (from AGENTS.md)

- Apply the proposed AGENTS.md rule replacement as the first implementation step. Use the source wording. Keep work within ticket scope, attach tests to changes, preserve existing tests, and use English for PRs and code comments. Page changes require PR media. [VERIFIED: AGENTS.md:12-17 and openspec/changes/add-layered-embeddings/proposal.md:15-19]
- Install with `uv sync`, run `uv run pytest` and `uv run ruff check .`. [VERIFIED: AGENTS.md:7-10]
- Keep requirement text in OpenSpec, read the delta before work, preserve the IDs and canonical references, and implement through GSD. The OpenSpec owner handles the context edit requested by the proposal and archive after merge. [VERIFIED: AGENTS.md:19-24, “GSD never edits `openspec/`”, and openspec/changes/add-layered-embeddings/proposal.md:26-29]

<phase_requirements>

## Phase Requirements

| ID | Source | Research support |
|---|---|---|
| EMB-001 | [Embedders](../../../openspec/changes/add-layered-embeddings/specs/embeddings/spec.md#requirement-emb-001-embedders) | Batch representation, independent golden vector, revision and loader checks, selection boundary |
| EMB-002 | [Offline tests and a clear model failure](../../../openspec/changes/add-layered-embeddings/specs/embeddings/spec.md#requirement-emb-002-offline-tests-and-a-clear-model-failure) | pytest marker, explicit cold-cache subprocess, opt-in quality test, CLI handoff |

</phase_requirements>

## Standard Stack

Use the model and NumPy versions probed in D2 as a starting point for the lockfile. Let uv resolve for the declared Python range and verify on the CI interpreter. The current runtime declares `requires-python = ">=3.11"`. CI runs `python-version: "3.11"` and `uv sync --locked`. [VERIFIED: pyproject.toml:5-9 and .github/workflows/ci.yml:19-29]

### Package Legitimacy Audit and environment availability

| Distribution | Local evidence | Role |
|---|---|---|
| model2vec | Cached wheel metadata: `Version: 0.12.1`, `Project-URL: Source, https://github.com/MinishLab/model2vec`. [VERIFIED: cached model2vec-0.12.1.dist-info/METADATA:2-3,30] | Pinned snapshot loading through its Hugging Face Hub dependency |
| numpy | Cached wheel metadata: `Version: 2.4.6`, `Requires-Python: >=3.11`. [VERIFIED: cached numpy-2.4.6.dist-info/METADATA:2-3,50] | Float32 batch allocation and zero-safe normalization |
| duckdb | Cached wheel metadata: `Version: 2.0.1`, `Project-URL: Source, https://github.com/duckdb/duckdb-python`. [VERIFIED: cached duckdb-2.0.1.dist-info/METADATA:2-3,28] | Listed in the milestone dependency task. Phase 24 owns store use. |

The package names come from the project's proposal. Live PyPI checks and registry legitimacy verdicts were outside this offline pass. Local tools report uv 0.13.8 and a uv-managed Python 3.11 interpreter. The cache holds the four snapshot files named in D2 under the specified revision. [VERIFIED: local wheel metadata, `uv --version`, `uv --offline python find 3.11`, snapshot directory listing and openspec/changes/add-layered-embeddings/design.md:18-22]

## Architecture Patterns

Explicit option → environment → runtime default → validated choice → hash or lazy model loader → batch of aligned vectors. An invalid choice stops before constructing either implementation. A model load failure propagates to the caller. [VERIFIED: openspec/changes/add-layered-embeddings/specs/embeddings/spec.md:3-9,26-31]

For the model path, use D2's allow-list and verify the revision at the snapshot boundary. Pass the returned directory to the model loader with `force_download=False`. The cached implementation declares `force_download: bool = True` and takes normalization from configuration unless requested explicitly. Use a sequence even for one input, and normalize only nonzero rows. [VERIFIED: cached model2vec/model.py:211-230,300-328 and openspec/changes/add-layered-embeddings/design.md:18-22]

## Don't Hand-Roll

Reuse `mnv.index.tokenize`. It contains `return TOKEN_RE.findall(text.lower())`. Apply the hash-specific stop words after tokenization so BM25 semantics remain intact. Use Python's SHA-256 and NumPy array operations. Keep snapshot lookup and local weight loading with the upstream libraries. [VERIFIED: src/mnv/index.py:24-37 and openspec/changes/add-layered-embeddings/design.md:18-22,30-35]

## Common Pitfalls

- Two processes can agree on a consistently wrong vector. Check expected coordinates and signs independently before comparing process outputs. [VERIFIED: openspec/changes/add-layered-embeddings/specs/embeddings/spec.md:11-19 and local Python hashlib probe]
- A developer's warm cache can hide the error path. Test the loader's failure translation in Phase 21 with an injected loader error. For a real cold-cache CLI check, create a fresh subprocess with cache/offline settings in place before imports. [VERIFIED: openspec/changes/add-layered-embeddings/design.md:30-35]
- Avoid reporting command acceptance from a factory test. Existing CLI dispatch constructs the `"index"`, `"search"` and `"serve"` parsers. The later ingest command should validate the backend, load it before opening the store, and map load failures exactly once. [VERIFIED: src/mnv/cli.py:33-74 and .planning/ROADMAP.md:116-122]

## Code Examples

For the deterministic example in EMB-001, a Python SHA-256 probe over the five retained tokens produced these signed coordinates before normalization. Use them as independent expected test data. [VERIFIED: local Python hashlib probe using openspec/changes/add-layered-embeddings/specs/embeddings/spec.md:11-19]

```python
expected = np.zeros(256, dtype=np.float32)
expected[[54, 83, 191, 236]] = 1
expected[3] = -1
expected /= np.sqrt(5)
```

## Validation Architecture

Use the existing pytest and Ruff suite. The lockfile records `name = "pytest"`, `version = "9.2.0"` and `name = "ruff"`, `version = "0.17.6"`. The project already configures `testpaths = ["tests"]`. [VERIFIED: uv.lock:361-364,377-380 and pyproject.toml:28-32]

| ID | Test at this phase | Evidence still due |
|---|---|---|
| EMB-001 | New focused tests for the independent oracle, exact cross-process equality, stop words, empty or tokenless inputs, batch row order, dtype and dimensions. Test option/environment/default selection and invalid choices. A loader double records revision, selected files and the local path passed to the model. | Phase 24 exercises invalid options and selection through the real ingest command. |
| EMB-002 | A function-scoped fixture sets the two D3 environment values for ordinary tests. Register and exclude the model marker by default. Stub load failure to test message and absence of fallback. Mark the actual three-text ranking comparison. | Phase 24 checks one-line stderr, exit status and absence of a new store in an isolated empty-cache command run. Record the opt-in model run result in the PR per the change task. |

Proposed quick check: `uv run pytest -q tests/test_embeddings.py`. Default gate: `uv run pytest` and `uv run ruff check .`. Run `uv run pytest --collect-only -q` and `uv run pytest --collect-only -q -m model` to compare selections, then run `uv run pytest -m model` explicitly. Add the focused test module, fixture and marker configuration with implementation. [VERIFIED: .github/workflows/ci.yml:22-29, openspec/changes/add-layered-embeddings/design.md:30-35 and tasks.md:3-9]

## Security Domain

The applicable controls are backend input validation and integrity of the model selection. Use a closed set of backend names, the fixed repository/revision and D2's allowed files. Keep errors limited to the model's identity. Authentication, sessions and application secrets have no planned role in this library. [VERIFIED: openspec/changes/add-layered-embeddings/proposal.md:15-24 and design.md:18-22]

## Assumptions Log and Open Questions

The cache inspection established availability of source and model files. Runtime success and parity with the proposed adapter remain execution checks. The owner of Phase 24 must retain both CLI acceptance scenarios until the command exists. [VERIFIED: .planning/ROADMAP.md:116-122 and openspec/changes/add-layered-embeddings/specs/embeddings/spec.md:26-41]
