---
phase: 12-meeting-api-get-api-meetings-id-ticket-21-api-002
verified: 2026-12-06T03:35:12Z
status: passed
score: 12/12 must-haves verified
covered_files:
  - ".planning/phases/12-meeting-api-get-api-meetings-id-ticket-21-api-002/12-01-PLAN.md"
  - ".planning/phases/12-meeting-api-get-api-meetings-id-ticket-21-api-002/12-01-SUMMARY.md"
  - ".planning/phases/12-meeting-api-get-api-meetings-id-ticket-21-api-002/12-02-PLAN.md"
  - ".planning/phases/12-meeting-api-get-api-meetings-id-ticket-21-api-002/12-02-SUMMARY.md"
  - "pyproject.toml"
  - "src/mnv/api.py"
  - "src/mnv/index.py"
  - "tests/test_api_meeting.py"
  - "tests/test_console_script.py"
  - "tests/test_index.py"
  - "uv.lock"
covered_digest: "v4:sha256:465b327b4c9abc05ed1ec2d51a5e9be07a989dab666e8145adfc92842b9abd9e"
behavior_unverified: 0
overrides_applied: 0
human_verification: []
---

# Phase 12: Meeting API: GET /api/meetings/<id> (ticket 21, API-002) Verification Report

**Phase Goal:** A client can open one meeting from the saved index through the meeting endpoint, as API-002 (meeting endpoint requirement) specifies in `openspec/changes/add-web-ui/specs/api/spec.md`. The saved index carries each meeting's title and utterances (CONTEXT D-07, the saved index is the only data source).
**Verified:** 2026-12-06T03:35:12Z
**Status:** passed
**Re-verification:** No. This is the first verification.

Sources read before verifying: `openspec/changes/add-web-ui/specs/api/spec.md` (API-002), `openspec/changes/add-web-ui/proposal.md`, `openspec/specs/index/spec.md` (IDX-001, the saved BM25 index), `openspec/specs/ingest/spec.md` (ING-001/002/003, the transcript readers). `openspec/changes/add-web-ui/design.md` does not exist; 12-CONTEXT.md also records this. ROADMAP has no success-criteria list for phase 12, so the must-haves are the phase goal plus the truths in 12-01-PLAN.md and 12-02-PLAN.md.

## Ticket Acceptance Criteria

| # | Criterion (ticket 21) | Status | Evidence |
|---|---|---|---|
| 1 | Existing id: 200 JSON with the meeting title and all its utterances | VERIFIED | Route `src/mnv/api.py:28`, response built at `src/mnv/api.py:48-52`. Test `tests/test_api_meeting.py::test_known_meeting_returns_title_and_every_utterance` (lines 35-55) PASSED: status 200, title `Weekly sync — 2026-11-03`, 13 utterances, each with speaker, start_seconds, time and text, equal to `read_transcript` output plus fixed anchors (Anna at 5 s, Anna at 260 s). Spot check on an index built from `data/`: weekly-sync 200 `application/json`, 13 utterances; product-review 200, 9 utterances; incident-retro 200, 6 utterances, first is Priya at 4 s. |
| 2 | Utterances in spoken order = transcript line/cue order (12-CONTEXT D-02) | VERIFIED | `src/mnv/index.py:69-72` copies utterances in reader order, no sort; `src/mnv/api.py:51` keeps that order. Test `test_utterances_keep_transcript_order_not_time_order` (lines 93-118) PASSED: `.txt` with times 30, 10, 20 returns `[A 30, B 10, C 20]`; `.vtt` with cues 30, 5 returns `[A 30, B 5]`. A sort by time would fail it. Also `tests/test_index.py::test_meeting_rows_carry_title_and_utterances_in_reader_order` PASSED. |
| 3 | Unknown id: 404, FastAPI default `{"detail": ...}` body (D-03) | VERIFIED | `src/mnv/api.py:56` raises `HTTPException(status_code=404, detail=MEETING_NOT_FOUND)`. Test `test_no_such_meeting_returns_404[no-such-meeting]` and `[2026-11-03-weekly-sync.txt]` PASSED, body `{"detail": "meeting not found"}`. Spot check: `GET /api/meetings/no-such-meeting` gave 404 with that body (the API-002 scenario). |
| 4 | Meeting with no utterances: 200 and an empty list | VERIFIED | Test `test_meeting_without_utterances_returns_empty_list` (lines 66-76) PASSED: `e.txt` with only `# Only title` returns exactly `{"meeting_id": "e", "title": "Only title", "utterances": []}`. |
| 5a | Title and utterances stored in the saved index, per-meeting field `title` (D-07/D-08) | VERIFIED | `src/mnv/index.py:68` writes `"title"`, lines 69-72 write `"utterances"`, lines 178-180 pass `transcript.title` and `transcript.utterances` into `build_index`. `FORMAT_VERSION = 2` at `src/mnv/index.py:20`. The endpoint tests prove the round trip through disk: `index_folder` saves the file and `create_app` reads it back with `load_index(index_dir)` (`src/mnv/api.py:31`) on each request. No transcript file is read at request time (api.py imports only `mnv.index` and `mnv.search`). |
| 5b | No title: return the meeting id, never null or empty (D-09) | VERIFIED | `src/mnv/api.py:50` returns `title or meeting_id`. Test `test_missing_title_falls_back_to_meeting_id` PASSED for `2026-11-17-incident-retro` (the `.vtt` sample), `n` (`.txt` with no `#` line) and `b` (`.txt` with a bare `#`). Spot check: incident-retro title is `2026-11-17-incident-retro`. |
| 6 | Existing suite and linter pass | VERIFIED | `uv run --locked pytest -q`: `177 passed in 0.65s`, exit 0. `uv run --locked ruff check .`: `All checks passed!`, exit 0. |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|---|---|---|
| 1 | Known meeting returns 200, title and all 13 utterances with speaker, start_seconds, time, text (plan 12-02, ticket check 1, D-01) | VERIFIED | Criterion 1 above. |
| 2 | Out-of-time-order transcript comes back in line or cue order (D-02) | VERIFIED | Criterion 2 above. Ordering invariant exercised by a named passing test. |
| 3 | `GET /api/meetings/no-such-meeting` returns 404 `{"detail": "meeting not found"}` (D-03) | VERIFIED | Criterion 3 above. |
| 4 | Meeting with a title line and no utterances returns 200 and `[]` (D-04) | VERIFIED | Criterion 4 above. |
| 5 | Meeting without a title returns its id as title (D-09) | VERIFIED | Criterion 5b above. |
| 6 | Saved rows carry raw title and reader-order utterances, FORMAT_VERSION 2, two builds byte-identical (D-07/D-08/D-10) | VERIFIED | Criterion 5a above. `tests/test_index.py::test_params_record_bm25_settings` asserts version 2. `tests/test_cli_index.py::test_two_builds_are_byte_identical` run by name: PASSED (it builds `data/` twice through `index_folder`, which now writes the new fields). |
| 7 | Missing, version-1 or damaged index returns 503 with one fixed message, no OS error text, no path | VERIFIED | `src/mnv/api.py:53-55`. `test_index_unavailable_returns_503` (5 cases) and `test_index_with_invalid_field_types_returns_503` (5 cases) PASSED; they assert no `Errno` and no tmp path in the body. |
| 8 | Full suite and ruff pass (12-01 and 12-02 truths merged) | VERIFIED | Criterion 6 above. |
| 9 | fastapi and httpx2 installed only after a human approved both at a blocking checkpoint (12-01, T-12-SC) | VERIFIED | Ticket 21 comment 10 asked the question (execute step blocked, ledger 02:59:34Z). Comment 11, a plain reply with no harness marker, reads "approved ... both fastapi (runtime) and httpx2 (dev)" and "Nothing else (no uvicorn)" (ledger line 185, 03:01:01Z). The project install came after: the `INSTALLER` and `REQUESTED` files that uv writes at install time were born at 03:02:38Z (`fastapi-0.165.2.dist-info`) and 03:02:39Z (`httpx2-2.18.0.dist-info`), and commit e8deb04 (dependency install) is at 03:02:51Z. Limit: harness comments post under the same login, so the author name alone does not prove a person; the reply's content and lack of a harness marker do. See Warning W-2 for the research-time scratch install. |
| 10 | pyproject has exactly one runtime dependency (fastapi) and httpx2 in the dev group | VERIFIED | `pyproject.toml:7` `"fastapi>=0.165.2"` is the only entry in `dependencies`; `pyproject.toml:15` `"httpx2>=2.18.0"` in `[dependency-groups] dev`. Installed Starlette's `testclient.py:26` imports `httpx2`, so httpx2 is the correct TestClient backend. |
| 11 | `tests/test_console_script.py` asserts the dependency list by exact equality | VERIFIED | `tests/test_console_script.py:23` `== ["fastapi>=0.165.2"]`; `test_entry_point_declared` PASSED by name. |
| 12 | `uv sync --locked` succeeds with the written uv.lock | VERIFIED | Every `uv run --locked` call above exited 0; `uv lock --check --offline`: `Resolved 24 packages`, exit 0. |

**Score:** 12/12 truths verified (0 present but behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
|---|---|---|---|
| `src/mnv/api.py` | `create_app` with `GET /api/meetings/{meeting_id}` | VERIFIED | 58 lines, substantive, used by `tests/test_api_meeting.py`. `verify.artifacts` 12-02: 4/4 passed. |
| `src/mnv/index.py` | Rows with title and utterances, FORMAT_VERSION 2 | VERIFIED | Lines 20, 68-72, 178-180. |
| `tests/test_api_meeting.py` | API-002 tests | VERIFIED | 171 lines, 18 test cases, all pass. |
| `tests/test_index.py` | Updated asserts and row test | VERIFIED | Old-shape asserts updated to the new row shape (not removed); new row test added. |
| `pyproject.toml`, `uv.lock`, `tests/test_console_script.py` | Dependencies and exact assert | VERIFIED | `verify.artifacts` 12-01: 3/3 passed. |

### Key Link Verification

| From | To | Via | Status |
|---|---|---|---|
| `src/mnv/api.py` | `src/mnv/search.py` | `load_index(index_dir)` per request (line 31), `format_time` (line 21) | WIRED |
| `src/mnv/api.py` | `src/mnv/index.py` | `from mnv.index import DEFAULT_INDEX_DIR, FORMAT_VERSION` (line 10), version check (line 32) | WIRED |
| `src/mnv/index.py` | `src/mnv/ingest.py` | `build_index(collected, titles, utterances)` (line 180) | WIRED |
| `tests/test_api_meeting.py` | `src/mnv/api.py` | `TestClient(create_app(...))` | WIRED |
| `tests/test_console_script.py` | `pyproject.toml` | `tomllib` exact-equality assert | WIRED |
| `pyproject.toml` | `uv.lock` | `uv lock --check` | WIRED |

`verify.key-links`: 12-02 4/4, 12-01 2/2 verified.

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|---|---|---|---|---|
| `api_meeting` response | `title`, `utterances` | `index.json` row, written by `index_folder` from `read_transcript` | Yes: spot check on `data/` returns the real titles and 13/9/6 utterances | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|---|---|---|---|
| Endpoint on the real sample index | `uv run --locked python <scratch>/spot.py` (builds `data/` into a temp index, calls 4 ids via TestClient) | weekly-sync 200 / 13; product-review 200 / 9; incident-retro 200, title = id, 6; no-such-meeting 404 `{"detail": "meeting not found"}` | PASS |
| Phase tests by name | `uv run --locked pytest -v tests/test_api_meeting.py tests/test_index.py -k ...` | 19 passed | PASS |
| Determinism and dependency pin | `pytest tests/test_cli_index.py::test_two_builds_are_byte_identical tests/test_console_script.py::test_entry_point_declared` | 2 passed | PASS |

### Probe Execution

Not applicable. No `scripts/` folder and no probe is declared in the plans.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|---|---|---|---|---|
| API-002 (meeting endpoint) | 12-01, 12-02 | See `openspec/changes/add-web-ui/specs/api/spec.md` | SATISFIED | Ticket criteria 1-3 above, including the spec scenario `no-such-meeting`. |

No orphaned requirements: `.planning/REQUIREMENTS.md` has no phase mapping column; API-002 (line 6) is the only ID named by the phase 12 ROADMAP entry and both plans.

### Decision Coverage

`check.decision-coverage-verify`: 10/10 CONTEXT decisions honored, none missing.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|---|---|---|---|---|---|---|
| `tests/test_api_meeting.py` | API-002 | 18 | 0 | Partial (criterion 1 compares with `read_transcript`, which also feeds the index) | Value | OK: fixed anchors (title, count 13, Anna 5 s, Anna 260 s, `00:04:20`) give an independent check |
| `tests/test_index.py` | API-002 (D-07) | all | 0 | No | Value | OK |
| `tests/test_console_script.py` | 12-01 | all | 0 | No | Value (exact list) | OK |

**Disabled tests on requirements:** 0. **Circular patterns:** 0 blocking. **Insufficient assertions:** 0.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|---|---|---|---|---|
| (all 7 changed files) | - | No `TBD`, `FIXME`, `XXX`, `TODO`, `HACK` | - | None |

Code review (12-REVIEW.md): one warning, WR-01 (invalid index data bypassed the 503), fixed in commit 9ff529d; disposition file shows 0 open.

### Warnings (do not block)

- **W-1: no server command ships yet.** The route is an ASGI app built by `create_app`, and every check calls it in process through TestClient. The repo has no server package and no start command (no uvicorn, no `mnv serve`). A server is out of scope by decision: 12-01-PLAN.md line 116 says "no server command is in scope (research A3)", 12-RESEARCH.md line 78 records the same, and the owner's approval in comment 11 says "Nothing else (no uvicorn)". The shared app and its launch belong with ticket 20 (phase 13, search API). No gap-closure plan in this phase could add a server without breaking that decision.
- **W-2: packages were tried before approval, during research.** `12-RESEARCH.md` lines 57, 71 and 478 say `uv add fastapi` and `uv add --dev httpx2` ran with network in a scratch copy, and tests ran there. That happened before the approval in comment 11 (03:01:01Z). The fastapi `RECORD` file in `.venv` has an inherited birth time of 02:29:33Z, which is consistent with a uv cache fill at that time (the uv cache itself was not inspected, and the sibling lane for ticket 20 could also have filled it). The install into this project came after approval, and the owner checked both packages and approved the same versions. No plan can undo this, so it is a process note for the owner, not a gap.
- **Info: narrower exception list than the plan text.** 12-02-PLAN.md line 224 lists six exception types for the 503 path; `src/mnv/api.py:53` catches three (`SearchError`, `KeyError`, `TypeError`). The explicit type checks added by the WR-01 fix make the other three unreachable for JSON input (`load_index` already turns `ValueError` into `SearchError`), and the 10 parametrized 503 tests pass.

### Human Verification Required

N/A. This is an internal API phase with no user-facing element. All acceptance criteria are checked by code and tests.

### Gaps Summary

No gaps. Every ticket criterion and plan truth has passing test evidence, the full suite and ruff are green, and the requirement API-002 is satisfied. Two warnings above are for the owner's information.

---

_Verified: 2026-12-06T03:35:12Z_
_Verifier: Claude (gsd-verifier)_
