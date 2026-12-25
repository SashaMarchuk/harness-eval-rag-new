---
phase: 45-shared-http-server
verified: 2026-12-25T12:55:49Z
status: passed
score: 24/24 must-haves verified
covered_files: [".planning/phases/45-shared-http-server/45-01-PLAN.md",".planning/phases/45-shared-http-server/45-01-SUMMARY.md",".planning/phases/45-shared-http-server/45-02-PLAN.md",".planning/phases/45-shared-http-server/45-02-SUMMARY.md",".planning/phases/45-shared-http-server/45-03-PLAN.md",".planning/phases/45-shared-http-server/45-03-SUMMARY.md",".planning/phases/45-shared-http-server/45-04-PLAN.md",".planning/phases/45-shared-http-server/45-04-SUMMARY.md",".planning/phases/45-shared-http-server/45-05-PLAN.md",".planning/phases/45-shared-http-server/45-05-SUMMARY.md","README.md","src/mnv/api.py","src/mnv/audit.py","src/mnv/catalog.py","src/mnv/catalog_keys.py","src/mnv/cli.py","src/mnv/config.py","src/mnv/find.py","src/mnv/http_limits.py","src/mnv/http_server.py","src/mnv/mcp_describe.py","src/mnv/mcp_fetch.py","src/mnv/mcp_search.py","src/mnv/providers.py","src/mnv/read_budget.py","src/mnv/store.py","tests/test_api.py","tests/test_cli_serve.py","tests/test_config.py","tests/test_config_docs.py","tests/test_http_access.py","tests/test_http_audit.py","tests/test_http_limits.py","tests/test_http_policy.py","tests/test_http_server.py"]
covered_digest: "v4:sha256:68ddb41c30d166d2d5d503c831a84faa0e134e44b0826bf614af86c5cab2a76a"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 45 shared HTTP server verification

Initial verification of OpenSpec task group 4 at review commit `e3d1083`. I checked the three roadmap criteria, 15 plan truths and six plan prohibitions against the active change, its task list and the configuration reference in `openspec/specs/providers/spec.md`. The rows below cover the checks in plan order. All paths under the source and test columns start at `src/mnv/` and `tests/` respectively.

## Goal achievement

| Plan | OpenSpec reference | Verdict | Evidence |
| --- | --- | --- | --- |
| 01 | ACC-006 first admin | Verified | `test_http_server.py:48` created Alex and issued a key through the CLI on an empty catalog. The session returned both stores with counts 2 and 1, dates and description. |
| 01, 03 | MCP-007 caller collections, MCP-010 right user | Verified | `test_http_access.py:131,199` checked names and counts for three principals, then removed the public grant. Bea saw only eng with count 2. `test_http_server.py:116` returned two collections for Alex and zero for Bea. |
| 01 | MCP-010 no key, ACC-004 expired and revoked | Verified | `test_http_server.py:86–140` checked 401 and the Bearer challenge for missing, malformed, unknown, expired, disabled and revoked credentials. GET, POST, DELETE and OPTIONS without credentials failed. The reader spy saw zero opens. |
| 01 | MCP-010 credential and session boundaries | Verified | `test_http_server.py:109–126` rejected URL credentials with and without a valid header. A second principal got 404 on all three session methods. The owner could close the session and subsequent calls returned 404. |
| 02 | API-001 billing discussion | Verified | `test_api.py:25–63,241–264,301` indexed sample files, got 200 with `2026-11-03-weekly-sync` first and compared all six fields, including 5 seconds and 00:00:05. Missing, empty and whitespace inputs gave 400. The k cases checked list lengths. |
| 02 | API-001 local only | Verified | `test_cli_serve.py:21–84` exercised 0.0.0.0, ::, a remote IPv4 address and a DNS name. Each returned 1, empty stdout and one stderr line containing both commands and “local only”. No app or listener was created. Localhost, IPv4 loopback and ::1 reached the mocked listener. |
| 02 | CFG-001 settings | Verified | `test_config.py:7–115` checked defaults, file values, environment overrides and invalid settings. `test_cli_config.py:80` exercised file precedence. |
| 03 | MCP-010 listener, host and origin | Verified | `test_http_policy.py:12–55` captured 127.0.0.1:8765, one worker and disabled access logging. Invalid hosts and origins gave 403. The proxy allowlist accepted its configured pair. `test_http_server.py:23–35` initialized at /mcp without Origin. The shared app returned 404 for local API and administrative routes. |
| 03 | ACC-003 matrix | Verified | `test_http_access.py:22–198` built four stores with counts 2, 1, 3 and 4. Alex saw all four, Bea saw eng and handbook, Dana saw finance and handbook via ops and public access. Each tool invocation traced exactly one scope lookup and checked every DuckDB open against the selected readable set. |
| 03 | ACC-003 isolation, MCP-009 error parity | Verified | The same fixture scanned raw responses and errors for hidden names, IDs, titles and text. It checked per-store counts, paged and filtered hits, all four expansion modes and full error equality for forbidden and absent IDs. The eng-1 duplicate pointed to finance-0. The meeting projection omitted the link. Concurrent searches kept distinct scopes (`test_http_access.py:264`). |
| 03 | ACC-002 live grant removal | Verified | `test_http_access.py:199–224` ran the CLI in a separate process with exit checking. Bea's next search in the existing session returned zero hits after removal of her last grant. Her old cursor failed. Key revocation then returned 401 with the challenge. |
| 03 | MCP-011 write attempt, MCP-010 tool list | Verified | `test_http_access.py:131–140,226–245` checked the exact three names, read-only hints and absent schema. An UPDATE on the server's live DuckDB connection raised a read-only error. The store bytes matched before and after. |
| 04 | ACC-005 audit, ACC-004 key handling | Verified | `test_http_audit.py:33–117` compared seven requests to seven entries with distinct IDs, timestamps, identity, endpoint, tool, scopes, counts, outcomes and latency. Default output excluded queries and result text. Opt-in logging redacted keys. Five denials yielded five records. The revoked request yielded one denial with zero results and no query even with logging enabled. |
| 04 | ACC-006 response cap | Verified | `test_http_limits.py:22–43,96–123` measured complete serialized replies at or below 2,000 characters, checked the truncation flag and recovered six unique IDs across pages. A Unicode response exceeded 2,000 bytes within the character budget. |
| 04 | ACC-006 tool and rate limits | Verified | `test_http_limits.py:46–216` exercised count limits, timeout and recovery for all three tools, a 140-character cap, interruption of active readers and remaining provider time. A second key continued after the first reached 429. The first recovered after the window elapsed. `test_http_audit.py:118` checked timeout and rate outcomes. |
| 05 | MCP-010, MCP-011 operator examples | Verified | README lines 264–287 show private notes, team incidents, public handbook and admin-only board. Lines 288–324 give the bearer client, profile limits, future OAuth 2.1 and protected resource metadata, prompt injection and human review. Lines 334–364 show TLS termination and header forwarding. Lines 365–398 show a oneshot unit for sync, build and enrich and a daily timer. |
| 05 | CFG-001 reference table | Verified | README lines 11–85 contain one configuration table. `test_config_docs.py:51–125` expanded role names and compared exact key, provider and default mappings to the loader, including enrichment, server, audit and limits. Duplicate rows fail the comparison. |

## Artifacts, wiring and data flow

GSD artifact checks passed for all 25 plan entries. The link matcher recognized one of eleven links. I verified all eleven directly through the Python imports, calls and exercised examples.

- Plan 01. `http_server.py` calls `catalog_keys.authenticate` on each request. The SQLite transaction checks active keys and enabled users before one call to `catalog.readable_collections`. The guard resolves only those names and handles the empty set explicitly. `register_describe` reads the request stores for actual DuckDB counts.
- Plan 02. `cli.py:714–723` checks loopback before calling `mnv.api.create_app`. `api.py:210` dispatches to saved-index search. The configuration test imports the loader and field definitions from `mnv.config`.
- Plan 03. `cli.py:411–415` passes the shared app to the listener. `http_server.py` registers `mcp_fetch.register_get` and `mcp_search.register_search` with the same request-local resolver. Fetch projects selected columns. Search passes filtered stores to `find.find`. Both use `store.open_store_reader` with guarded read-only connections.
- Plan 04. `SharedServer.call_tool` applies the read budget and `http_limits.bounded_result`. The outer middleware invokes `audit.audit_request`, whose finally block appends one record to the audit file.
- Plan 05. `test_config_docs.py:323–402` reads the README blocks, invokes the CLI, runs the supplied Python client against the in-process ASGI app and checks Dana's three collections. It runs the refresh commands and checks the timer and proxy settings.

## Verification checks

- `uv run --offline ruff check .` passed.
- Four separate `uv run --offline pytest -q tests/<module>.py::<test>` checks each passed. These were `test_http_access::test_live_revocations_and_empty_scope`, `test_http_server::test_session_ownership_and_live_revocation`, `test_http_audit::test_denials_are_logged_once` and `test_http_limits::test_timeout_interrupts_active_reader`.
- No phase probe scripts or deferred human checks were declared. The changed source, tests and README had no unresolved debt markers.

## Requirements coverage

All three roadmap checks passed. The core scenarios appear in plans 01–03 above. The deferred HTTP scenarios appear in plans 01, 03 and 04. The README review appears in plans 02 and 05. No phase requirement was orphaned.

`uv run --offline pytest` finished with 2,336 passed and five model tests deselected by the existing default in `pyproject.toml` (247.81 seconds). All 28 shared HTTP tests passed. No gaps or human checks remain.
