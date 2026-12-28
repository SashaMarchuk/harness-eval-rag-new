---
phase: 87-ticket-176-path-checks-for-every-entry-point
verified: 2026-12-28T11:30:44Z
status: passed
score: 7/7 must-haves verified
covered_files: [".planning/phases/87-ticket-176-path-checks-for-every-entry-point/87-01-PLAN.md",".planning/phases/87-ticket-176-path-checks-for-every-entry-point/87-01-SUMMARY.md",".planning/phases/87-ticket-176-path-checks-for-every-entry-point/87-02-PLAN.md",".planning/phases/87-ticket-176-path-checks-for-every-entry-point/87-02-SUMMARY.md","README.md","openspec/changes/quality-and-security/specs/security/spec.md","openspec/specs/sources/spec.md","src/mnv/api.py","src/mnv/audit.py","src/mnv/build.py","src/mnv/catalog.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/doctor.py","src/mnv/enrich.py","src/mnv/enrich_cache.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/http_server.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/manifest.py","src/mnv/mcp_fetch.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/path_checks.py","src/mnv/retrieval_eval.py","src/mnv/role_chat.py","src/mnv/routing.py","src/mnv/search.py","src/mnv/semantic.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/upload.py","src/mnv/web.py","tests/test_build_lifecycle.py","tests/test_cli_add.py","tests/test_cli_sync.py","tests/test_enrich_cache.py","tests/test_path_checks.py","tests/test_path_local.py","tests/test_path_requests.py","tests/test_web.py"]
covered_digest: "v4:sha256:df64638ac24a23446fd6c8445f09dcd5f2410e8975134a88ec779415bd93be8e"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 7/7
  gaps_closed: []
  gaps_remaining: []
  regressions: []
decision_coverage:
  honored: 7
  total: 7
  not_honored: []
---

# Phase 87 — Ticket 176 path checks

Fresh verification of plan 87-01 against SEC-003 in `openspec/changes/quality-and-security/specs/security/spec.md`. The phase has one requirement and no separate roadmap success criteria.

Ticket 176, comment 3 governs the verdict. “A path the local user states is that person's own authority. A name or path that comes from a file, a store, a request or an agent is not.” The lead also specified that “The stated path, resolved once, becomes the root for everything read below it.”

Ticket 176, comment 21 accepts the behavior at commit `6bc6f51` (recursive folder discovery). “There are no upload or static-file routes in this product now. No route is added for this ticket.” The lead also ruled that “Everything else is a remark, not a failure: further unusual names of files that lie inside the root, differences between commands in the wording of a skip, and more rows for the escape table.”

## Observable truths

| Check | Status | Evidence |
| --- | --- | --- |
| SEC-003 escape table | Verified | The 21 cases across three test files passed. Each audit hook detected a deliberate open through an alias. The refusal cases recorded zero outside opens. |
| Local controls | Verified | `test_local_authority` ran absolute, parent and symlink variants. It checked resolved configuration paths, the saved source identity, index and store files, search results and evaluation output. |
| Ticket acceptance | Verified | README.md now documents file paths and the tested routes. The phase 87 implementation diff includes no ranking or translation changes. |
| CLI failure ordering | Verified | Both regression cases passed. Each command returned 1, printed the skip before the original error and recorded zero outside opens. |

## CLI evidence

Ticket 176, comment 27 controls the final check. “Print the same `skipped` lines as on success, before the error line. Do it in one place that serves both commands, whatever the later error is. The exit code and the error text stay as they are.”

`src/mnv/cli.py:710–717` owns the skip list. Both commands pass it into discovery at lines 732–735 and 853–854. The list reaches `ingest.py:113` through `store.py:536–537` or `index.py:167`. The shared `finally` prints and flushes the same formatted lines on return or exception before the handler at line 637. The diff from the parent of `3e25093` (CLI correction) preserves the diagnostics at `index.py:195` and `store.py:311`, the repair text and the return value at `cli.py:243`.

`tests/test_path_local.py:30–128` creates `empty.txt` and an outside link named `escape.txt`. The subprocess combines both output streams and asserts the command result is 1. For each command, the first line was `skipped\t<command>\tescape.txt`. The second was `mnv: error: cannot read empty.txt: no utterances. Check the input path and file permissions.` The hook saw only `empty.txt` in the folder and no outside open. The sentinel stayed intact.

## Evidence by entry point

- `tests/test_path_local.py:20` checks index, ingest, direct directory reads and sync. The outside file and directory links produced no outside open. The CLI reported skips. The cases at line 25 checked both commands with only an escaping link. Each returned one error naming the skipped link. Index and ingest retained the internal file link. Sync skips all discovered links under its existing policy. The file probe guard at line 142 confirms containment before `is_file`. The new audit assertion at line 101 records only `valid.txt` in the input folder. Lines 119–123 check the skip output for the three filename forms and the encoded directory. The control records one outside open. `ingest.py:109–113` checks the name and target before the file probe. `sources.py:157–160` skips unsafe directories before recursion. Lines 446–454 report skipped entries and check each filename before reading.
- `tests/test_path_checks.py:30` covers parent, absolute, drive, drive-relative, UNC, mixed and encoded forms. The manifest cases exercise routing, sync, stale removal, rollback and link targets. Other cases check source and collection names, Drive IDs and titles, staging, database sidecars and index files. The subprocesses assert the outside directory retains only the original sentinel with its original contents.
- `tests/test_path_checks.py:285` reads a DOCX with parent and absolute member names. The reader returned the synthetic paragraph and left the sentinel intact.
- `tests/test_path_requests.py:26` covers the HTTP and MCP matrix through actual dispatch. It checks raw and encoded requests, including double encoding, and one error per rejected tool call. It confirms tool schemas and checks the database's explicit refusal of external SQL reads. The shared HTTP guard returned an empty 503 for a collection link redirected to an outside store. The audit hook recorded no open there. The HTTP apps lack upload and static routes. Multipart and static requests returned 404 with no outside open.

## Artifacts and wiring

Both declared artifacts passed `verify.artifacts`. Pytest executed the matrix. The README examples match the tested local paths, link handling and request behavior.

Direct inspection verified both Python imports and live calls.

| Link | Evidence | Status |
| --- | --- | --- |
| sources.py → path_checks.py | Lines 26, 219, 231 and 313–321 validate destination and stored paths before reuse, rollback and removal. Line 402 checks stale rows before unlink. | Verified |
| routing.py → path_checks.py | Lines 26 and 163–164 validate the meeting ID and pass the stored source and cache path to `cache_path` before reading bytes. | Verified |

The GSD `verify.key-links` command reported 0/2 because it looked for file paths. Both callers import `mnv.path_checks` and call `cache_path` as shown above. The manifest test feeds real SQLite rows through both callers. The shared helper checks the source prefix and each resolved component. The request tests use synthetic indexed meetings and a local catalog. The Drive fixture supplies metadata independently of the cache code.

## Checks

| Command | Result |
| --- | --- |
| `uv run --offline --frozen pytest -q tests/test_path_{checks,local,requests}.py` | 21 passed in 11.97 s |
| `uv run --offline --frozen pytest -q tests/test_path_local.py::test_skipped_link_reported_before_empty_transcript_error` | 2 passed in 1.80 s |
| `HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run --no-sync pytest -q` | 3,780 passed, 5 model tests deselected, 1 expected failure in 412.28 s |
| `uv run --no-sync ruff check .` | All checks passed |
| `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` | 26 passed, 0 failed |

The plan declares no separate shell probes.

### Decision coverage

All seven context decisions matched shipped artifacts. The plan and roadmap both map SEC-003 to this phase. No unclaimed requirement surfaced.

### Test quality audit

All 21 path tests ran. No disabled cases or circular expected values surfaced. The checks compare fixed input, error counts, preserved file contents and recorded open events. The scan found no unresolved debt markers or placeholder implementations. `_PLACEHOLDER` in `command_provider.py` is a regular expression for argument substitution.

### Advisory

None.

### Human verification and gaps

None.

## Ticket 251 — Historical plan 87-02 verification (2026-12-28T08:40:34Z)

**Status: passed.** All three plan checks passed. The four earlier checks remain documented above. The roadmap lists SEC-003 and no additional success criteria.

The lead's correction controls the Drive verdict. “The lead takes back the word "name" for Drive files in rule 3 of the earlier decision on ticket 176: the rule covers the Drive file ID and the derived cache name.”

| Check | Status | Evidence |
| --- | --- | --- |
| SEC-003, Drive | Verified | The fake listing returned `new` for all seven requested titles as plain text. Two additional Docs also synced. The manifest matched the original titles, expected hashed filenames, resolved parents and payload bytes. The audit found zero payload writes outside the team cache, including temporary files. The test accounts separately for the manifest database and its sidecars. |
| SEC-003, prune | Verified | The internal link returned 0, removed one orphan and retained the exact live snapshot. The external link returned 1, printed one error naming `linked` and preserved every cache filename and byte. |
| Routing replay | Verified | An in-memory pytest fixture delayed the return of the first `_routing_rows` call by 1.1 seconds. The second build still matched the complete first row, including `routed_at`. Only the test patches `mnv.routing.now_utc`. |

### Offline evidence

Each node ran with `uv run --offline pytest -q`. The replay used `uv run --offline python -c` with the fixture above and `pytest.main`.

- `tests/test_path_checks.py::test_derived_paths[drive]` passed. The invalid ID matrix produced errors before fetch. The newline became a space in output. The title rule chose `eng`, and the rename retained the meeting ID.
- `tests/test_path_checks.py::test_derived_paths[manifest]` passed. Sync and routing refused escape paths and a different source cache. Invalid suffixes raised `PathError`. The outside audit detected no access.
- `tests/test_enrich_cache.py::test_prune_collection_links` passed both variants.
- `tests/test_build_lifecycle.py::test_refused_replacement_keeps_indexed_meeting` passed with the delay.

### Wiring and scope

GSD verified both test artifacts. Its link scanner missed the Python imports. Direct inspection confirmed both links. `sources.py` imports `mnv.path_checks` at line 27, validates the ID at line 547 and calls `cache_path` at line 214. `cache_name` checks the suffix and hashes the ID. `enrich.py` imports `child` and checks each entry before directory inspection. A path error returns before the prune call. README line 21 already describes the observed cache behavior.

The Drive fixtures exercise SRC-003 and SRC-004 alongside SEC-003. Comment 12 superseded the earlier dot and extension exceptions. See the current verdict below.

## Ticket 251 — Verification after the accepted files correction

The current run checked both plans at `00b2e7c` (accepted files review). Earlier results above describe the previous revisions. The roadmap maps both plans to SEC-003 (path checks). The four original checks and three follow-up checks have evidence. No plan listed a separate probe or a deferred human check.

**Verdict** — All three follow-up checks passed. Ticket 251, comment 12 controls the Drive cases. “SRC-002 wins and stays unchanged.” The lead also specified “names that start with `.` are skipped, a Google Doc is accepted with any other title, every other file needs a listed suffix.”

| Check | Current evidence |
| --- | --- |
| SEC-003, SRC-002 and SRC-003 (Drive sync) | `tests/test_path_checks.py::test_derived_paths[drive]` passed. Five Docs and five corresponding `.txt` uploads each produced `new`. A sixth upload checked newline replacement. The five extensionless uploads and `notes` were skipped. Both file types skipped `...` and `../../outside.txt`. The upload `.draft` was skipped. Only the 11 accepted IDs reached fetch and the manifest. The title rule chose `eng`. The same ID retained its meeting ID on rename. |
| SEC-003 (cache audit) | The subprocess checked original manifest names, hashed filenames, resolved parents and payload bytes. Every recorded payload write, including staging, had `cache/team` as its direct parent. The hook accounts separately for the manifest and its sidecars. The outside sentinel and directory listing stayed intact. |
| SEC-003 (invalid paths) | The Drive fixture rejected all seven invalid ID forms before fetch. `tests/test_path_checks.py::test_derived_paths[manifest]` passed. Invalid suffixes raised `PathError`. Sync and routing rejected unsafe stored paths, cross-source paths and escaping links. The outside hook saw no opens. |
| SEC-003 (internal link) | `tests/test_enrich_cache.py::test_prune_collection_links[internal]` passed. The command returned 0, removed the orphan and preserved the exact live snapshot. The unrelated regular file `report%2F.txt` did not interrupt the scan. |
| SEC-003 (external link) | `tests/test_enrich_cache.py::test_prune_collection_links[external]` passed. The command returned 1 with empty standard output and one error naming `linked`. All cache names and bytes matched the snapshot before pruning. |
| Routing replay | `tests/test_build_lifecycle.py::test_refused_replacement_keeps_indexed_meeting` passed. A temporary pytest fixture waited 1.1 seconds after the first row read. The measured interval was 1.187 seconds. Both complete row sets matched, including the timestamp. The test fixes only `mnv.routing.now_utc`. |

Each named case ran separately with `HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run --no-sync pytest -q` and its node ID. The replay used the same environment with `uv run --no-sync python -c` and `pytest.main` to wrap `_routing_rows` in memory. The fixture asserted two reads, an interval of at least one second and full equality.

The artifact checker passed both entries in each plan. The link scanner missed Python imports. Direct inspection confirmed the calls. `sources.py:547` checks the ID before fetch. Lines 554–566 apply the leading-dot, Doc and suffix filters. The title validator and punctuation exception are gone. Lines 105–108 and 213–214 derive the filename and validate the destination. Lines 226, 310–318 and 399 check stored paths before reuse or cleanup. `routing.py:164` checks the path before reading. `enrich.py:427–433` sends every link through `child` before following it and returns on a path error. The failed-result guard precedes deletion. README line 21 matches these results.

### Notes

The named tests compare fixed inputs, observed file access, command results and independent snapshots. The scan found no disabled acceptance tests or unresolved debt markers. No human checks remain for the ticket.

### Current checks

| Command | Result |
| --- | --- |
| `UV_OFFLINE=1 uv run pytest -q` | 3,873 passed, 5 deselected, 1 expected failure in 642.48 s. |
| `UV_OFFLINE=1 uv run ruff check .` | All checks passed |
| `openspec validate --all --strict` | 26 passed, 0 failed |
