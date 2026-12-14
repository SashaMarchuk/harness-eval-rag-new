# Phase 33 — OpenAI-compatible provider

## User Constraints

<canonical_refs>

- openspec/changes/add-providers-and-readers/proposal.md
- openspec/changes/add-providers-and-readers/design.md
- openspec/changes/add-providers-and-readers/tasks.md
- openspec/changes/add-providers-and-readers/specs/providers/spec.md
- openspec/changes/add-providers-and-readers/specs/embeddings/spec.md

</canonical_refs>

## Summary

Build the transport and JSON reply contract first, then the embedding backend and store integration. Give CLI and MCP callers a way to pass the selected role configuration all the way to the embedding operation. The existing CLI loads configuration before dispatch but forwards it only to ingest and config check. Ingest currently passes just the selected alias to storage. [VERIFIED: src/mnv/cli.py:175-201,227-240]

## Architectural Responsibility Map

| Capability | Owner | Planning decision |
| --- | --- | --- |
| Role selection | CLI and configuration | Reuse the validated role and honor the existing credential-name exception for `MNV_EMBEDDER`. Validate required options for the role actually being used. [VERIFIED: src/mnv/config.py:138-173 and src/mnv/cli.py:227-240] |
| Chat and JSON | Provider adapter | Share the client, per-role concurrency bound and retry policy. Scope negotiated format to the endpoint/model/role for the process. Supply schema and a caller check to a reusable item-level API. [CITED: openspec/changes/add-providers-and-readers/design.md#d1-providers-openai-compatible-endpoints-per-role-plus-a-command-provider] |
| Embedding and storage | Embedding backend and DuckDB writer | Use a single probed instance per ingest. Pass its actual identity and dimension into the existing transaction. Preserve digest-based skips and staged publication. [VERIFIED: src/mnv/store.py:179-251] |
| Retrieval | Semantic search, eval, MCP | Resolve the stored identity against the configured remote role and check model and dimension. Use the query prefix in all query paths. The page and API search already call the lexical index. [VERIFIED: src/mnv/semantic.py:37-53,87-99 and src/mnv/eval.py:62-65 and src/mnv/api.py:191-219] |

## Project Constraints (from AGENTS.md)

Use `uv sync`, `uv run pytest` and `uv run ruff check .`. Test every change, keep the core offline and preserve the pinned local backend, default hash tests and cache-only model tests. Keep work ticket-scoped. Use portable paths and English PRs and comments. Apply PR media rules to page changes. OpenSpec owns requirements, GSD owns implementation, and archive the change after milestone PR merge. Milestone requirements use the original IDs, titles and delta-spec links. Read the linked scenarios and retain canonical proposal, design and delta references in plans. [VERIFIED: AGENTS.md:7-29]

## Standard Stack and Package Legitimacy Audit

| Runtime distribution | Registry and seam observation | Disposition |
| --- | --- | --- |
| `httpx` | Verified PyPI 0.29.0 identifies encode/httpx as its source. Its universal wheel SHA-256 is `6734dcf742ced6e8018e45d3f9f7728975b6b3e1085a24f3e2c056069d858bd1`. [Release metadata](https://pypi.org/pypi/httpx/0.29.0/json) | [VERIFIED] Compare the resolved wheel against this digest. Preserve the existing httpx2 test dependency. |
| `jsonschema` | Verified PyPI 4.26.0 identifies python-jsonschema/jsonschema as its source. Its universal wheel SHA-256 `d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce` matches uv.lock. [Release metadata](https://pypi.org/pypi/jsonschema/4.26.0/json) | [VERIFIED] Add a direct declaration at the locked version. |

The original heuristic flagged unavailable download statistics and HTTPX release age. The package identities and artifact digests above were verified independently against PyPI. Plan 33-01 checks these digests during normal lockfile review.

## Architecture Patterns

1. Route chat, format negotiation and embeddings through a single JSON POST helper. Keep transport retries, format rejection and one invalid-reply correction as separate counters. Exercise a real retry delay in the acceptance case, and inject the sleeper for exhaustion and delay caps. Use bounded messages containing operation and HTTP status. [CITED: openspec/changes/add-providers-and-readers/specs/providers/spec.md]
2. Build the input batch with original indices. Choose the query/document prefix before enforcing the final character budget. Count cuts once per input before HTTP retries. Restore blank rows locally, validate indices, cardinality, dimension and finite floats, then normalize. Emit cuts in the ingest run report. [CITED: openspec/changes/add-providers-and-readers/specs/embeddings/spec.md]
3. For an existing store, parse the remote model identity from the rightmost dimension separator so model tags can contain colons. Check configured model against stored metadata before sending user text. Keep local class metadata available before model construction. Probe on new store creation or first changed input and reuse that instance. Test full rollback if a later batch fails. [VERIFIED: src/mnv/store.py:179-251 and tests/test_store.py:154-184]
4. Pass the resolved configuration through CLI semantic, eval and MCP search. In guarded SQL, derive both binder macro types and the execution UDF type from the same store dimension. Retain the deadline and subprocess kill, constant-expression preflight and lazy worker creation. Pass expected identity and effective nonsecret role settings to the worker, resolving the credential by environment name. Query schema inspection and SQL without embedding should generate zero HTTP requests. [VERIFIED: src/mnv/mcp_query_safety.py:25-31,94-155,175-204 and src/mnv/mcp_embed_worker.py:10-20 and src/mnv/mcp_query.py:71-105]

## Don't Hand-Roll

Use the existing configuration schema, DuckDB writer, query admission and redaction helpers. Use a JSON Schema validator for nested constraints and a caller-supplied check for role semantics. Keep the later classify and judge interfaces in phase 34. [VERIFIED: src/mnv/config.py:93-124,227-237 and .planning/ROADMAP.md, phase 34] [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/]

## Common Pitfalls

- The SQL preflight currently binds a placeholder built with `_VECTOR_TYPE = f"FLOAT[{DIMENSION}]"`; changing the final UDF alone leaves a 256-wide placeholder. Include a real SQL cosine query against a 1024-wide fake-backed store. [VERIFIED: src/mnv/mcp_query_safety.py:25-31,105-155]
- The autouse fixture calls `monkeypatch.setenv("MNV_EMBEDDER", "hash")`. Explicitly remove it in tests of YAML selection and retain it in tests proving the stored identity wins during queries. [VERIFIED: tests/conftest.py:6-10]
- Validate model response envelopes and inner JSON separately. Cache a supported mode across fresh calls and test independent configurations. Send a concise validation detail in the correction prompt. Keep the original request immutable across attempts. [CITED: openspec/changes/add-providers-and-readers/specs/providers/spec.md]

## Code Examples

The application owns the HTTP client lifetime and can close pooled connections using `with httpx.Client() as client:`. Validate decoded content with `jsonschema.validate(instance, schema)` before invoking role checks. [CITED: https://www.python-httpx.org/advanced/clients/] [CITED: https://python-jsonschema.readthedocs.io/en/stable/validate/]

## Validation Architecture

<phase_requirements>

| OpenSpec ID | Test placement | Evidence to collect |
| --- | --- | --- |
| CFG-004 | New provider tests | Scripted in-process HTTPX MockTransport, with explicit DNS and IPv4/IPv6 denial including loopback. Capture body, header presence, request timing, active request count and sanitized failure output. Inject httpx.ReadTimeout and test retries for timeout, 429, 5xx, 401 and exhaustion. |
| CFG-005 | New embedding contract tests | Assert raw probe, indexed ordered batches, dimensions omission/inclusion, distinct prefixes, bounded final text and reported cut count. |
| CFG-006 | New chat tests | Inspect all format attempts, cached and prompt-only requests, local schema/role failures, exactly one correction, and success of a subsequent independent item. |
| EMB-001 | Extend embedding, store, CLI semantic/eval and MCP tests | Exercise fresh ingest via explicit config, local overrides, float32/unit norms, zero rows, mismatched identities, dynamic SQL binding, worker query prefix, old local stores and rollback. |

</phase_requirements>

Run targeted tests per task, then `uv run pytest` and `uv run ruff check .` per wave. Install the scripted transport and the same IP/DNS guard in each Python subprocess using test-only bootstrap code. Exchange scripts and sanitized request observations through temporary files or pipes. Include README local multilingual and hosted examples exercised against the config loader with synthetic credential names. [VERIFIED: AGENTS.md:7-17 and openspec/changes/add-providers-and-readers/tasks.md:11-15]

## Security Domain

Check authorization-header secrecy with a server that echoes the marker in a failure body. Examine errors, logs and produced artifacts. Keep credential values out of stored identity, worker argv and retry diagnostics. Check response shape before constructing database vectors, and keep SQL time and input budgets effective during remote calls. [VERIFIED: src/mnv/config.py:138-163,227-237 and src/mnv/mcp_query_safety.py:19-23,175-204] [CITED: openspec/changes/add-providers-and-readers/specs/providers/spec.md]

## Environment Availability and Open Questions

The worktree has uv 0.13.8. The planned integration tests require only in-process transport handlers, local pipes or files and synthetic input. Research inspected code and package metadata; the proposed acceptance tests are implementation work. [VERIFIED: uv --version and openspec/changes/add-providers-and-readers/tasks.md:11-15]

The provider spec leaves the treatment of a single word longer than the entire character budget open. Select a deterministic policy, count the cut, and test that the final upstream input obeys the limit. [CITED: openspec/changes/add-providers-and-readers/specs/providers/spec.md]
