---
phase: 87-ticket-176-path-checks-for-every-entry-point
verified: 2026-12-28T02:57:57Z
status: passed
score: 3/3 must-haves verified
covered_files: [".planning/phases/87-ticket-176-path-checks-for-every-entry-point/87-01-PLAN.md",".planning/phases/87-ticket-176-path-checks-for-every-entry-point/87-01-SUMMARY.md","README.md","src/mnv/api.py","src/mnv/audit.py","src/mnv/build.py","src/mnv/catalog.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/doctor.py","src/mnv/enrich.py","src/mnv/enrich_cache.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/http_server.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/manifest.py","src/mnv/mcp_fetch.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/path_checks.py","src/mnv/retrieval_eval.py","src/mnv/role_chat.py","src/mnv/routing.py","src/mnv/search.py","src/mnv/semantic.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/upload.py","tests/test_cli_add.py","tests/test_cli_sync.py","tests/test_path_checks.py","tests/test_path_local.py","tests/test_path_requests.py"]
covered_digest: "v4:sha256:ec9c12a22232d622f59768f8424dfc88529e46f22c99a7b9cfd54addc1f4660f"
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 7
  total: 7
  not_honored: []
---

# Phase 87 — Ticket 176 path checks

Initial verification of plan 87-01 against SEC-003 in `openspec/changes/quality-and-security/specs/security/spec.md`. The phase has one requirement and no separate roadmap success criteria.

Ticket 176, comment 3 governs the verdict. “A path the local user states is that person's own authority. A name or path that comes from a file, a store, a request or an agent is not.” The lead also specified that “The stated path, resolved once, becomes the root for everything read below it.”

## Observable truths

| Check | Status | Evidence |
| --- | --- | --- |
| SEC-003 escape table | Verified | The 17 cases across three test files passed. Each audit hook detected a deliberate open through an alias. The refusal cases recorded zero outside opens. |
| Local controls | Verified | `test_local_authority` ran absolute, parent and symlink variants. It checked resolved configuration paths, the saved source identity, index and store files, search results and evaluation output. |
| Ticket acceptance | Verified | README.md now documents file paths and the tested routes. All four required checks passed. The diff from the planning commit to the review commit includes no ranking or translation changes. |

## Evidence by entry point

- `tests/test_path_local.py:18` checks index, ingest, direct directory reads and sync. The outside file and directory links produced no outside open. The CLI reported skips. Index and ingest retained the internal file link. Sync skips all discovered links under its existing policy. The file probe guard at line 85 confirms containment before `is_file`.
- `tests/test_path_checks.py:30` covers parent, absolute, drive, drive-relative, UNC, mixed and encoded forms. The manifest cases exercise routing, sync, stale removal, rollback and link targets. Other cases check source and collection names, Drive IDs and titles, staging, database sidecars and index files. The subprocesses assert the outside directory retains only the original sentinel with its original contents.
- `tests/test_path_checks.py:285` reads a DOCX with parent and absolute member names. The reader returned the synthetic paragraph and left the sentinel intact.
- `tests/test_path_requests.py:26` covers the HTTP and MCP matrix through actual dispatch. It checks raw and encoded requests, including double encoding, and one error per rejected tool call. It confirms tool schemas and checks the database's explicit refusal of external SQL reads. The HTTP apps lack upload and static routes. Multipart and static requests returned 404 with no outside open.

## Artifacts and wiring

Both declared artifacts passed `verify.artifacts`. Pytest executed the matrix. The README examples match the tested local paths, link handling and request behavior.

The generic `verify.key-links` matcher reported 0/2 for the prose descriptions in the plan. Direct inspection verified both Python imports and live calls.

| Link | Evidence | Status |
| --- | --- | --- |
| sources.py → path_checks.py | Lines 26, 214, 226 and 308–316 validate destination and stored paths before reuse, rollback and removal. Line 397 checks stale rows before unlink. | Verified |
| routing.py → path_checks.py | Lines 26 and 163–164 validate the meeting ID and pass the stored source and cache path to `cache_path` before reading bytes. | Verified |

The manifest test feeds real SQLite rows through both callers. The shared helper checks the source prefix and each resolved component. The request tests use synthetic indexed meetings and a local catalog. The Drive fixture supplies metadata independently of the cache code.

## Checks

| Command | Result |
| --- | --- |
| `uv run --offline --frozen pytest -q tests/test_path_{checks,local,requests}.py` | 17 passed |
| `uv run --offline --frozen pytest -q` | 3,770 passed, 5 model tests deselected, 1 expected failure in 444.08 s |
| `uv run --offline --frozen ruff check .` | All checks passed |
| `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` | 26 passed, 0 failed |

Individual pytest spot checks also passed for `test_local_authority[parent]`, `test_derived_paths[manifest]` and `test_request_escapes`. The plan declares no separate shell probes.

### Decision coverage

All seven context decisions matched shipped artifacts. The plan and roadmap both map SEC-003 to this phase. No unclaimed requirement surfaced.

### Test quality audit

All 17 path tests ran. No disabled cases or circular expected values surfaced. The checks compare fixed input, error counts, preserved file contents and recorded open events. The scan found no unresolved debt markers or placeholder implementations.

### Human verification and gaps

None.
