---
phase: 18-move-page-rendering-out-of-api-py-into-web-py-ticket-28
verified: 2026-12-06T07:37:08Z
status: human_needed
score: 9/9 must-haves verified
covered_files:
  - .planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/18-01-PLAN.md
  - .planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/18-01-SUMMARY.md
  - .planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/ui-check/18-meeting-page.png
  - .planning/phases/18-move-page-rendering-out-of-api-py-into-web-py-ticket-28/ui-check/18-search-results.png
  - src/mnv/api.py
  - src/mnv/web.py
  - tests/test_page_layout.py
covered_digest: "v4:sha256:8c6ec9b8c777fcf9bd96f371bd2ff063cb649fdc3b51a859c345118b466549cf"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Prohibition (test tier, no wired check): no existing test under tests/ was edited, deleted, renamed, skipped or weakened"
    expected: "Accept the verifier's evidence: `git diff --name-status --diff-filter=MDRTUXB main HEAD -- tests/` is empty; the only change under tests/ is `A tests/test_page_layout.py`"
    why_human: "unverified-prohibition — human review recommended. Test-tier prohibition with no wired, fail-first-proven check in the repo; the evidence is a one-off git command run by the verifier"
  - test: "Prohibition (test tier, no wired check): .github/, pyproject.toml, uv.lock, openspec/ and data/ unchanged; src/ changes only api.py and web.py"
    expected: "Accept the verifier's evidence: `git diff --name-only main HEAD -- src .github pyproject.toml uv.lock openspec data` lists only src/mnv/api.py and src/mnv/web.py"
    why_human: "unverified-prohibition — human review recommended. No wired check; evidence is a one-off git command"
  - test: "Prohibition (test tier, no wired check): no response changes (URL, status, header, HTML, JSON, /openapi.json)"
    expected: "Accept the verifier's capture: 44 responses (22 URLs x app with index / app without index, incl. /openapi.json, /docs, /redoc) plus the route table, rendered at main (2732b72) and at HEAD, are byte-identical in status, all headers and body (`cmp` exit 0)"
    why_human: "unverified-prohibition — human review recommended. The capture script lives in the verifier's scratchpad, not in the repo; the 395 existing tests pin behaviour but are not a fail-first proof of this prohibition"
  - test: "Prohibition (judgment tier): no scope creep — no new route or feature, no UI change, no renamed moved functions, no merged stylesheets/page shells, no third module, no APIRouter, no re-export of page names from mnv.api"
    expected: "Non-authoritative verifier verdict: HOLDS. index_page, meeting_page, _render_page, _render_result keep their names; _STYLE (web.py:32) and _PAGE_STYLE (web.py:115) are still separate; no APIRouter/include_router in src/; src changes only api.py and web.py; api.py has no top-level import of mnv.web. Side note: .planning/REQUIREMENTS.md flips WEB-001 to [x] (bookkeeping only; WEB-001 shipped in phase 14, commit bb3cec4)"
    why_human: "unverified-prohibition — human review recommended. Judgment-tier prohibitions in an unattended run get an LLM verdict only, never an authoritative pass"
---

# Phase 18: Move page rendering out of api.py into web.py (ticket 28) Verification Report

**Phase Goal:** The search page and meeting page routes and their HTML rendering live in src/mnv/web.py. The JSON routes stay in src/mnv/api.py, one app serves both, and every response stays byte-identical. The PRC-001 media check then sees page changes as UI changes.
**Verified:** 2026-12-06T07:37:08Z
**Status:** human_needed (every truth verified; the only human items are the four plan prohibitions, which GSD never auto-passes in an unattended run)
**Re-verification:** No — initial verification

Base: `main` = merge-base = `2732b72`. `git diff 2732b72 2b024a6 -- src tests` is empty, so the SUMMARY's base `2b024a6` has the same code.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | AC1: no HTML page route or HTML rendering in src/mnv/api.py | ✓ VERIFIED | `grep -cE 'HTMLResponse\|from html import\|escape\(\|text/html\|<html\|<!doctype' src/mnv/api.py` → `0` (same grep on `main:src/mnv/api.py` → `22`). Only `@app.get` in api.py: lines 197 (`/api/search`) and 210 (`/api/meetings/{meeting_id}`). The single `escape` hit in api.py is a comment about JSON escapes (line 26). No top-level `mnv.web` import; lazy import at api.py:195 |
| 2 | AC2: search page and meeting page routes defined in src/mnv/web.py | ✓ VERIFIED | web.py:165 `register_search_page` → web.py:168 `@app.get("/", response_class=HTMLResponse)`; web.py:183 `register_meeting_page` → web.py:186 `@app.get("/meetings/{meeting_id}", ...)`. Renderers `_PAGE_STYLE` (115), `_render_result` (125), `_render_page` (139) moved to web.py. Runtime: `/ mnv.web index_page`, `/meetings/{meeting_id} mnv.web meeting_page` |
| 3 | AC3: JSON routes stay in src/mnv/api.py | ✓ VERIFIED | Runtime: `/api/search mnv.api api_search`, `/api/meetings/{meeting_id} mnv.api api_meeting`; test_json_route_is_not_defined_in_a_ui_path passes for both |
| 4 | AC4: one FastAPI app (create_app in mnv.api) serves pages and JSON, same route order as base | ✓ VERIFIED | api.py:191-216: one `FastAPI(title="mnv API")`, page routes added via `register_search_page(app, index_dir)` (208) and `register_meeting_page(app, index_dir)` (214). Route table at HEAD equals main: `/api/search`, `/`, `/api/meetings/{meeting_id}`, `/meetings/{meeting_id}` (compared byte-for-byte in the capture) |
| 5 | AC5: existing tests pass unchanged; ruff clean | ✓ VERIFIED | `uv run pytest` → `401 passed in 2.11s`; `uv run ruff check .` → `All checks passed!`; `git diff --name-status main HEAD -- tests/` → only `A tests/test_page_layout.py`; with `--diff-filter=MDRTUXB` → empty. No skip/xfail in the new test file. `ruff format --check` flags 24 files repo-wide, none of them api.py, web.py or test_page_layout.py |
| 6 | AC6: PR touches src/mnv/web.py so the media check classifies it as UI; screenshot committed | ✓ VERIFIED | `ui_paths(git diff --name-only main HEAD)` → `['src/mnv/web.py']` (UI_PATH_GLOBS line 18 `"src/mnv/web.py"`). Real `check()`: empty body → 4 problem lines naming `src/mnv/web.py`; body linking `ui-check/18-search-results.png` → `[]`. Both PNGs committed in 5bca875 (44884 and 68045 bytes); viewed: search page with query `billing` and 2 Weekly sync results; meeting page "Product review — 2026-11-10" with 9 utterances. HEAD renders `/?q=billing` with 2 results, matching the screenshot |
| 7 | No behaviour change: URLs and rendered HTML identical | ✓ VERIFIED | Verifier's own capture (`git archive main src` vs `git archive HEAD src`, import path asserted): 22 URLs x 2 apps (index built from data/ / missing index) = 44 responses, covering `/`, blank q, results, no-match, `<script>` query, repeated q, 3 meeting pages, 404 and 503 pages, both JSON routes incl. 400s, `/openapi.json`, `/docs`, `/redoc`; status + all headers (content-length, content-type) + body + route table → `cmp` exit 0, IDENTICAL. Moved code in the diff is verbatim |
| 8 | Both modules import first in a fresh interpreter (cycle broken) | ✓ VERIFIED | `uv run python -I -c "import mnv.api"` and `"import mnv.web"` both exit 0; test_module_imports_first_in_a_fresh_interpreter passes for both |
| 9 | Layout test proves page routes in a UI path (red on base, green now) | ✓ VERIFIED | `uv run pytest tests/test_page_layout.py` → 6 passed. Red on base checked by the verifier: in the `main` source tree all four endpoints have module `mnv.api`, and `ui_paths(['src/mnv/api.py'])` → `[]`, so both page cases fail at main |

**Score:** 9/9 truths verified (0 present, behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/web.py` | page routes + search page renderers + register functions | ✓ VERIFIED | `verify.artifacts` passed; wired from api.py:195 and called at 208/214 |
| `src/mnv/api.py` | JSON API, lookups, create_app composition point | ✓ VERIFIED | `verify.artifacts` passed |
| `tests/test_page_layout.py` | layout proof, 6 cases | ✓ VERIFIED | 55 lines, 6 passing cases, uses the real `check_pr_media.ui_paths` |
| `ui-check/18-search-results.png` | PR screenshot | ✓ VERIFIED | 44884 bytes, real rendered page |
| `ui-check/18-meeting-page.png` | PR screenshot | ✓ VERIFIED | 68045 bytes, real rendered page |

`gsd-tools query verify.artifacts` → `all_passed: true, 5/5`, exit 0.

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| src/mnv/api.py | src/mnv/web.py | lazy import in create_app + register calls | WIRED | Tool reported "Pattern not found" (exit 1), a false negative: its `^...$` anchors are not applied per line. Manual `grep -nE '^    from mnv\.web import register_meeting_page, register_search_page$' src/mnv/api.py` → line 195. Runtime route table confirms the wiring |
| src/mnv/web.py | src/mnv/api.py | top-level import of lookups | WIRED | Same tool false negative. Manual `grep -nE '^from mnv\.api import \($' src/mnv/web.py` → line 16 |
| tests/test_page_layout.py | .github/scripts/check_pr_media.py | load by path, call `media.ui_paths` | WIRED | Tool: verified |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| web.py index_page | `results` | `mnv.api._search_results(index_dir, q, DEFAULT_K)` over the saved index | Yes (`/?q=billing` → 2 results, `/?q=status` → 1) | ✓ FLOWING |
| web.py meeting_page | `meeting` | `mnv.api._load_meeting(index_dir, meeting_id)` | Yes (3 meeting pages render) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `uv run pytest -q` | 401 passed | ✓ PASS |
| Lint | `uv run ruff check .` | All checks passed! | ✓ PASS |
| WEB-001 scenario still holds | `uv run pytest tests/test_web.py::test_scenario_status_page_lists_incident_retro tests/test_page_layout.py` | 7 passed | ✓ PASS |
| Byte-identical responses main vs HEAD | scratchpad `render.py` on both trees + `cmp` | 44 responses + route table IDENTICAL | ✓ PASS |
| Media check classifies PR as UI | `check_pr_media.check(files, '')` / with PNG link | problems / `[]` | ✓ PASS |
| Fresh-interpreter imports | `python -I -c "import mnv.api"` / `mnv.web` | both exit 0 | ✓ PASS |

### Probe Execution

Not applicable: no `scripts/*/tests/probe-*.sh` exist and the phase declares no probes.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| WEB-001 | 18-01 | Search page (openspec/changes/add-web-ui/specs/web/spec.md) | ✓ SATISFIED (unchanged) | Page moved verbatim; scenario test passes; responses byte-identical. Implemented in phase 14 (bb3cec4); this branch also ticks its checkbox in .planning/REQUIREMENTS.md |
| WEB-002 | 18-01 | Meeting view page | ✓ SATISFIED (unchanged) | Meeting pages byte-identical |
| WEB-003 | 18-01 | Results open the meeting at the cited time | ✓ SATISFIED (unchanged) | `meeting_href` links in results byte-identical |
| PRC-001 | 18-01 | UI pull requests show the change (openspec/changes/add-web-ui/specs/contributing/spec.md) | ✓ SATISFIED for the branch | Screenshots committed; `check()` passes once the PR body links one. Linking it in the PR description is a ship-step task |

ROADMAP lists no new requirements for this phase, so there are no orphaned IDs.

### Decision Coverage

Skipped: no CONTEXT.md in the phase directory (`check.decision-coverage-verify` → `skipped: true, reason: "CONTEXT.md missing"`).

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_page_layout.py | PRC-001 (layout) | 6 | 0 | No (oracle is the real `.github/scripts/check_pr_media.py`, not the system under test) | Value (`ui_paths([...]) == [file]` / `== []`, import exit code 0) | OK |

**Disabled tests on requirements:** 0. **Circular patterns detected:** 0. **Insufficient assertions:** 0.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | No TBD/FIXME/XXX/TODO/HACK/placeholder in api.py, web.py or test_page_layout.py | - | - |
| src/mnv/api.py | 195 | Function-level import to break the api↔web cycle | ℹ️ Info | Documented with a comment; flagged in SUMMARY as assumption A1 for reviewer acceptance |
| .planning/REQUIREMENTS.md | 7 | WEB-001 flipped to `[x]` although ROADMAP says "none new" | ℹ️ Info | Bookkeeping only; WEB-001 is implemented and tested |

### Human Verification Required

No `<human-check>` blocks exist in 18-01-PLAN.md, so nothing was harvested. All four items are the plan's `must_haves.prohibitions`. GSD rules flag a prohibition as "unverified-prohibition — human review recommended" when no wired, fail-first-proven check exists in the repo (test tier) or when it is judgment tier. The verifier found evidence that each one holds. Note on a rule conflict: `prohibition-probe.md` describes a stricter hard gate (`gaps_found`) for test-tier prohibitions without a wired check, but the verifier's own instructions say to flag them like judgment items, never hard-gate. This report follows the verifier instructions. The plan items carry no `check_*` descriptor, and that gate supports only node-test and eslint checks, so it cannot run on this Python project.

### 1. Existing tests untouched (test tier)

**Test:** Confirm no existing test was edited, deleted, renamed, skipped or weakened.
**Expected:** `git diff --name-status --diff-filter=MDRTUXB main HEAD -- tests/` is empty (verifier: empty); only `A tests/test_page_layout.py`.
**Why human:** No wired check in the repo; evidence is a one-off git command.

### 2. CI, dependencies and specs untouched (test tier)

**Test:** Confirm .github/, pyproject.toml, uv.lock, openspec/, data/ unchanged and src/ changes only api.py and web.py.
**Expected:** `git diff --name-only main HEAD -- src .github pyproject.toml uv.lock openspec data` → `src/mnv/api.py`, `src/mnv/web.py` (verifier: exactly these).
**Why human:** No wired check in the repo.

### 3. No response change (test tier)

**Test:** Confirm no URL, status, header, HTML, JSON or /openapi.json change.
**Expected:** Verifier capture of 44 responses + route table at main vs HEAD is byte-identical.
**Why human:** The capture script is in the verifier's scratchpad, not committed.

### 4. No scope creep (judgment tier)

**Test:** Review the diff of src/mnv/api.py and src/mnv/web.py for anything beyond the move.
**Expected:** Verifier verdict (non-authoritative): holds. Names kept, two stylesheets still separate, no APIRouter, no third module, no re-export from mnv.api.
**Why human:** Judgment-tier prohibitions never auto-pass.

### Gaps Summary

No gaps. All six acceptance criteria and the no-behaviour-change check are met with direct evidence. Status is `human_needed` only because the four plan prohibitions are flagged for human sign-off by GSD rules; each has verifier evidence that it holds. A ship-step reminder (not a gap): the PR description must link one of the committed screenshots, or the PRC-001 CI check fails.

---

_Verified: 2026-12-06T07:37:08Z_
_Verifier: Claude (gsd-verifier)_
