---
phase: 18-move-page-rendering-out-of-api-py-into-web-py-ticket-28
verified: 2026-12-06T07:48:15Z
status: passed
score: 13/13 must-haves verified (9 truths VERIFIED, 4 prohibitions PASSED (override))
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
overrides_applied: 4
overrides:
  - must_have: "MUST NOT edit, delete, rename, skip, mark as expected-failure or weaken any existing test under tests/; the only change under tests/ is the new tests/test_page_layout.py"
    reason: "Human sign-off on the verifier's evidence, re-run fresh at HEAD a0558a9: `git diff --name-status main HEAD -- tests/` lists only `A tests/test_page_layout.py`; with `--diff-filter=MDRTUXB` it is empty; the new file has no skip/xfail; `uv run pytest` -> 401 passed. main and base 2b024a6 have identical src and tests (`git diff --quiet 2b024a6 main -- src tests` exit 0; they differ only in .planning/ files)"
    accepted_by: "SashaMarchuk (ticket 28 comment 9)"
    accepted_at: "2026-12-06"
  - must_have: "MUST NOT change the media check, CI or dependencies: .github/ (check_pr_media.py, both workflows, the PR template), pyproject.toml, uv.lock, openspec/ and data/ stay byte-for-byte unchanged since 2b024a6, nothing is installed, and src/ changes only in src/mnv/api.py and src/mnv/web.py"
    reason: "Human sign-off on the verifier's evidence, re-run fresh at HEAD a0558a9: `git diff --name-only main HEAD -- src .github pyproject.toml uv.lock openspec data` lists only src/mnv/api.py and src/mnv/web.py; `git diff --quiet 2b024a6 main -- src tests .github pyproject.toml uv.lock openspec data` exit 0, so main equals base 2b024a6 on these paths"
    accepted_by: "SashaMarchuk (ticket 28 comment 9)"
    accepted_at: "2026-12-06"
  - must_have: "MUST NOT change any response: no URL, status code, header, page HTML, JSON body or /openapi.json byte changes; the 44-response before/after capture shows no diff"
    reason: "Human sign-off on the verifier's evidence, re-run fresh: a new capture script (22 URLs x app with index / app without index = 44 responses, incl. /openapi.json, /docs, /redoc, 404/503/400 cases, plus the route table) over `git archive main src` and `git archive HEAD src`, status + all headers + body, gives `cmp` exit 0 (43394 bytes each)"
    accepted_by: "SashaMarchuk (ticket 28 comment 9)"
    accepted_at: "2026-12-06"
  - must_have: "MUST NOT go beyond the ticket: no new feature or route, no UI change, no renaming of the moved functions (index_page, meeting_page, _render_page, _render_result) or of the private lookups, no merging of the two stylesheets or the two page shells, no third module, no APIRouter, no re-export of page names from mnv.api"
    reason: "Human sign-off; fresh evidence at HEAD a0558a9: names index_page (web.py:169), meeting_page (187), _render_page (139), _render_result (125) kept; _STYLE (32) and _PAGE_STYLE (115) still separate; route table unchanged (4 routes, base order); 0 APIRouter/include_router in src/; api.py diff only removes the moved code, rewords the module docstring, and adds the lazy import (195) and two register calls (208, 214); no lookup def removed or renamed; no page name re-exported from mnv.api; only api.py and web.py changed in src/"
    accepted_by: "SashaMarchuk (ticket 28 comment 9)"
    accepted_at: "2026-12-06"
re_verification:
  previous_status: human_needed
  previous_score: 9/9
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 18: Move page rendering out of api.py into web.py (ticket 28) Verification Report

**Phase Goal:** The search page and meeting page routes and their HTML rendering live in src/mnv/web.py. The JSON routes stay in src/mnv/api.py, one app serves both, and every response stays byte-identical. The PRC-001 media check then sees page changes as UI changes.
**Verified:** 2026-12-06T07:48:15Z
**Status:** passed
**Re-verification:** Yes — after human sign-off on the four plan prohibitions (previous status human_needed, commit a0558a9)

Base: `main` = merge-base = `2732b72`. `git diff --quiet 2b024a6 main -- src tests .github pyproject.toml uv.lock openspec data` exits 0, so the plan's base `2b024a6` and `main` have the same code on every checked path. Nothing changed since the previous report: `git diff --name-only a0558a9 HEAD` is empty, the worktree is clean, and `verification.fingerprint` gives the same `covered_digest` as before. All evidence below was re-run in this pass.

## Human sign-off

Ticket 28 comment 9 (https://github.com/SashaMarchuk/harness-eval-rag-new/issues/28#issuecomment-7453853489), author SashaMarchuk (association OWNER), 2026-12-06T07:42:07Z, verbatim:

> Accepted, SashaMarchuk: all 4 prohibitions hold on the verifier's evidence (no existing test changed, only api.py and web.py in src, 44 responses byte-identical main vs HEAD, no scope creep). No extra checks needed. Verify can pass. Remember a committed screenshot in the PR description (PRC-001).

Provenance note: the harness also posts its comments from the SashaMarchuk account. Comment 9 has no `harness:v1` marker, unlike every harness comment on the ticket. That marker is the only sign that a person wrote it. It came 54 seconds after the harness "blocked" comment (comment 8).

The sign-off was applied only after fresh evidence confirmed each prohibition still holds (see table below).

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence (fresh, this pass) |
|---|-------|--------|-----------------------------|
| 1 | AC1: no HTML page route or HTML rendering in src/mnv/api.py | ✓ VERIFIED | `grep -cE 'HTMLResponse\|from html import\|escape\(\|text/html\|<html\|<!doctype' src/mnv/api.py` → `0` (on `main:src/mnv/api.py` → `22`). Only `@app.get` in api.py: line 197 `/api/search`, line 210 `/api/meetings/{meeting_id}`. No top-level `mnv.web` import; lazy import at api.py:195 |
| 2 | AC2: search page and meeting page routes defined in src/mnv/web.py | ✓ VERIFIED | Runtime route table: `/ mnv.web index_page web.py`, `/meetings/{meeting_id} mnv.web meeting_page web.py`. web.py:165 `register_search_page`, 168 `@app.get("/")`; 183 `register_meeting_page`, 186 `@app.get("/meetings/{meeting_id}")`; renderers `_PAGE_STYLE` (115), `_render_result` (125), `_render_page` (139) |
| 3 | AC3: JSON routes stay in src/mnv/api.py | ✓ VERIFIED | Runtime: `/api/search mnv.api api_search api.py`, `/api/meetings/{meeting_id} mnv.api api_meeting api.py`; `test_json_route_is_not_defined_in_a_ui_path` passes for both |
| 4 | AC4: one FastAPI app (create_app in mnv.api) serves pages and JSON, base route order | ✓ VERIFIED | api.py:191-216: one `FastAPI(title="mnv API")`; register calls at 208 and 214. Route table at HEAD and main, both `[/api/search, /, /api/meetings/{meeting_id}, /meetings/{meeting_id}]`, byte-identical in the capture |
| 5 | AC5: existing tests pass unchanged; ruff clean | ✓ VERIFIED | `uv run pytest -q` → `401 passed in 3.46s`; `uv run ruff check .` → `All checks passed!`; `git diff --name-status main HEAD -- tests/` → only `A tests/test_page_layout.py`; with `--diff-filter=MDRTUXB` → empty; 0 skip/xfail in the new file |
| 6 | AC6: PR touches src/mnv/web.py so the media check sees a UI PR; screenshot committed | ✓ VERIFIED | Real `.github/scripts/check_pr_media.py` on `git diff --name-only main HEAD`: `ui_paths` → `['src/mnv/web.py']`; `check(files, '')` → 4 problem lines; `check` with a body linking `ui-check/18-search-results.png` → `[]`. PNGs committed in 5bca875: 44884 and 68045 bytes. Viewed in this pass: the search page for `billing` shows 2 "Weekly sync — 2026-11-03" results; the meeting page "Product review — 2026-11-10" shows 9 utterances |
| 7 | No behaviour change: URLs and rendered HTML identical | ✓ VERIFIED | New capture script written in this pass (not the earlier one): `git archive main src` vs `git archive HEAD src`, import path asserted per tree, index built from data/. 22 URLs x 2 apps = 44 responses (`/`, blank and space q, results, no-match, `<script>` q, repeated q, 3 meeting pages, 404 page, JSON search incl. k=1, k=999 (400), missing q (400), bad k (400), JSON meeting + 404, `/openapi.json`, `/docs`, `/redoc`; 503 cases on the no-index app). Status + all headers + body + route table → `cmp` exit 0, 43394 bytes each |
| 8 | Both modules import first in a fresh interpreter | ✓ VERIFIED | `uv run python -I -c "import mnv.api"` and `"import mnv.web"` both exit 0; the 2 fresh-interpreter tests pass |
| 9 | Layout test proves page routes in a UI path (red on base, green now) | ✓ VERIFIED | `uv run pytest tests/test_page_layout.py tests/test_web.py::test_scenario_status_page_lists_incident_retro` → 7 passed. Red on base re-checked: in the extracted `main` tree all four endpoints have module `mnv.api`, and `ui_paths(['src/mnv/api.py'])` → `[]`, so both page cases fail at main |

### Prohibitions

| # | Prohibition | Tier | Status | Evidence |
|---|-------------|------|--------|----------|
| P1 | No existing test edited, deleted, renamed, skipped or weakened | test | PASSED (override) | Fresh: `git diff --name-status --diff-filter=MDRTUXB main HEAD -- tests/` empty; only `A tests/test_page_layout.py`. Override: human sign-off, accepted by SashaMarchuk (ticket 28 comment 9) on 2026-12-06 |
| P2 | .github/, pyproject.toml, uv.lock, openspec/, data/ unchanged; src/ only api.py and web.py | test | PASSED (override) | Fresh: `git diff --name-only main HEAD -- src .github pyproject.toml uv.lock openspec data` → `src/mnv/api.py`, `src/mnv/web.py`. Override: accepted by SashaMarchuk (ticket 28 comment 9) on 2026-12-06 |
| P3 | No response change (URL, status, header, HTML, JSON, /openapi.json) | test | PASSED (override) | Fresh: 44-response + route-table capture main vs HEAD, `cmp` exit 0. Override: accepted by SashaMarchuk (ticket 28 comment 9) on 2026-12-06 |
| P4 | No scope creep | judgment | PASSED (override) | Fresh: moved names kept; `_STYLE` and `_PAGE_STYLE` separate; 0 APIRouter/include_router; api.py diff only removes the moved code, rewords the module docstring, and adds the lazy import and two register calls; no lookup renamed; no re-export. Override: accepted by SashaMarchuk (ticket 28 comment 9) on 2026-12-06 |

Why overrides and not VERIFIED: GSD never auto-passes a test-tier prohibition with no wired, fail-first check in the repo, or any judgment-tier prohibition. They need a human decision. The sign-off above is that decision. The fresh evidence shows that each one still holds.

**Score:** 13/13 must-haves (9/9 truths VERIFIED, 4/4 prohibitions PASSED (override)); 0 present, behavior-unverified.

### Advisory (New Scope, Unevidenced)

None.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/web.py` | page routes, search page renderers, register functions | ✓ VERIFIED | `verify.artifacts` passed; wired from api.py:195, called at 208/214 |
| `src/mnv/api.py` | JSON API, lookups, create_app composition point | ✓ VERIFIED | `verify.artifacts` passed |
| `tests/test_page_layout.py` | layout proof, 6 cases | ✓ VERIFIED | 6 passing cases; uses the real `check_pr_media.ui_paths` |
| `ui-check/18-search-results.png` | PR screenshot | ✓ VERIFIED | 44884 bytes, real rendered page (viewed) |
| `ui-check/18-meeting-page.png` | PR screenshot | ✓ VERIFIED | 68045 bytes, real rendered page (viewed) |

`gsd-tools query verify.artifacts` → `all_passed: true, 5/5`, exit 0.

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| src/mnv/api.py | src/mnv/web.py | lazy import in create_app + register calls | WIRED | Tool: "Pattern not found" (exit 1), a known false negative: it does not apply `^...$` per line. Manual `grep -nE '^    from mnv\.web import register_meeting_page, register_search_page$' src/mnv/api.py` → line 195; runtime route table confirms |
| src/mnv/web.py | src/mnv/api.py | top-level import of lookups | WIRED | Same tool false negative. Manual `grep -nE '^from mnv\.api import \($' src/mnv/web.py` → line 16 |
| tests/test_page_layout.py | .github/scripts/check_pr_media.py | load by path, `media.ui_paths` | WIRED | Tool: verified |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| web.py index_page | `results` | `mnv.api._search_results(index_dir, q, DEFAULT_K)` over the saved index | Yes (`/?q=billing` → 2 results in the capture) | ✓ FLOWING |
| web.py meeting_page | `meeting` | `mnv.api._load_meeting(index_dir, meeting_id)` | Yes (3 meeting pages render, 200) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `uv run pytest -q` | 401 passed | ✓ PASS |
| Lint | `uv run ruff check .` | All checks passed! | ✓ PASS |
| Layout + WEB-001 scenario | `uv run pytest tests/test_page_layout.py tests/test_web.py::test_scenario_status_page_lists_incident_retro` | 7 passed | ✓ PASS |
| Byte-identical responses | scratchpad `render.py` on main and HEAD trees + `cmp` | 44 responses + route table identical | ✓ PASS |
| Media check classifies PR as UI | `check_pr_media.ui_paths` / `check` | `['src/mnv/web.py']`; 4 problems / `[]` | ✓ PASS |
| Fresh-interpreter imports | `python -I -c "import mnv.api"` / `mnv.web` | both exit 0 | ✓ PASS |

### Probe Execution

Not applicable: no `scripts/*/tests/probe-*.sh` exist and the phase declares no probes.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| WEB-001 | 18-01 | Search page (openspec/changes/add-web-ui/specs/web/spec.md) | ✓ SATISFIED (unchanged) | Moved verbatim; scenario test passes; responses byte-identical |
| WEB-002 | 18-01 | Meeting view page | ✓ SATISFIED (unchanged) | Meeting pages byte-identical |
| WEB-003 | 18-01 | Results open the meeting at the cited time | ✓ SATISFIED (unchanged) | Result links byte-identical |
| PRC-001 | 18-01 | UI pull requests show the change (openspec/changes/add-web-ui/specs/contributing/spec.md) | ✓ SATISFIED for the branch | Screenshots committed; `check()` passes once the PR body links one (ship step) |

ROADMAP: "Requirements: none new". The roadmap gives a goal and no separate success criteria. Each goal clause maps to a truth: routes and rendering in web.py (T1, T2), JSON in api.py (T3), one app (T4), byte-identical (T7), media check sees UI (T6). No orphaned IDs.

### Decision Coverage

Skipped: no CONTEXT.md in the phase directory (`check.decision-coverage-verify` → `skipped: true, reason: "CONTEXT.md missing"`).

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_page_layout.py | PRC-001 (layout) | 6 | 0 | No (oracle is the real `.github/scripts/check_pr_media.py`) | Value | OK |

**Disabled tests on requirements:** 0. **Circular patterns detected:** 0. **Insufficient assertions:** 0.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | 0 TBD/FIXME/XXX/TODO/HACK in api.py, web.py, test_page_layout.py | - | - |
| src/mnv/api.py | 195 | Function-level import to break the api↔web cycle | ℹ️ Info | Documented with a comment |
| .planning/REQUIREMENTS.md | 7 | WEB-001 ticked `[x]` although ROADMAP says "none new" | ℹ️ Info | Bookkeeping only |

### Human Verification Required

None. No `<human-check>` blocks in 18-01-PLAN.md (`grep -c human-check` → 0). The four prohibitions that made the previous status human_needed are now resolved by the human sign-off and recorded as overrides.

### Gaps Summary

No gaps. All nine truths have fresh direct evidence. All four prohibitions still hold on fresh evidence and carry the owner's sign-off. Ship-step reminder (not a gap): the PR description must link one of the committed screenshots under `ui-check/`, or the PRC-001 CI check fails.

---

_Verified: 2026-12-06T07:48:15Z_
_Verifier: Claude (gsd-verifier)_
