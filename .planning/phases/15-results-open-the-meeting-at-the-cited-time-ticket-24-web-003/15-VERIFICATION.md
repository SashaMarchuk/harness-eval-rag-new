---
phase: 15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003
verified: 2026-12-06T06:31:59Z
status: passed
score: 15/15 must-haves verified (14 VERIFIED, 1 PASSED (override))
covered_files:
  - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/15-01-PLAN.md
  - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/15-01-SUMMARY.md
  - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-long-meeting-target.png
  - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-search-results.png
  - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-weekly-sync-t-181.png
  - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-weekly-sync-t-5.png
  - src/mnv/api.py
  - src/mnv/web.py
  - tests/test_web.py
  - tests/test_web_meeting.py
covered_digest: "v4:sha256:375a89b22831938270f62f4fa3aa7227ea464d3a600091b6d27085a9ccb13cd3"
behavior_unverified: 0
overrides_applied: 1
overrides:
  - must_have: "Results pointing to different lines of the same meeting each land on their own line"
    reason: "Accepted as a known limitation by the owner: two results whose cited lines start in the same whole second land on the first of those lines. This needs two lines in the same second with the first over 120 words, which our transcripts don't have. No fix and no follow-up ticket. Verifier note (not the owner's words): the same cause and precondition also make a single result for such a line land on the earlier line."
    accepted_by: "SashaMarchuk (ticket 24 comment 13)"
    accepted_at: "2026-12-06T06:31:59Z"
re_verification:
  previous_status: human_needed
  previous_score: 14/15
  previous_report_commit: c3e1b8a
  gaps_closed:
    - "Ticket 24 criterion 4, same-second collision: owner accepted it as a known limitation (ticket 24 comment 13, 2026-12-06T06:28:12Z, admin). Recorded as an override; the human_verification item is removed."
  gaps_remaining: []
  regressions: []
decision_coverage:
  honored: 10
  total: 10
  not_honored: []
---

# Phase 15: Results open the meeting at the cited time (ticket 24, WEB-003) Verification Report

**Phase Goal:** A person who clicks a search result lands on the cited line of that meeting, highlighted and in view. Requirement: WEB-003.
**Verified:** 2026-12-06T06:31:59Z
**Status:** passed
**Re-verification:** Yes. The previous report (commit c3e1b8a) was `human_needed` with one item. The owner has since answered it, so this report records an override.

I read the WEB-003 text (openspec/changes/add-web-ui/specs/web/spec.md), proposal.md and the PRC-001 spec (openspec/changes/add-web-ui/specs/contributing/spec.md). This change has no design.md.

## What changed since the previous report

- **Code:** nothing. `git diff --stat c3e1b8a HEAD` is empty, and HEAD is c3e1b8a. c3e1b8a itself only added this file. The last commit to touch `src/` or `tests/` is cb91381, which is older than the previous report. The `verification.fingerprint` digest is unchanged (`375a89b2…`).
- **Owner decision:** ticket 24 comment 13 accepts the same-second limitation. The verifier read it with `gh issue view 24`:
  - Author SashaMarchuk, posted 2026-12-06T06:28:12Z. The repository reports `admin` permission for that account.
  - It is a person's reply with no harness marker. It answers the worker question in comment 12.
  - Text: "Accepted as a known limitation, SashaMarchuk: two results whose cited lines start in the same whole second land on the first of those lines. This needs two lines in the same second with the first over 120 words, which our transcripts don't have. No fix and no follow-up ticket. Verify can pass." The comment also says the question text was cut off. The acceptance still names the limitation in full, so it does not depend on the cut-off text.

## Ticket 24 acceptance criteria

| # | Criterion | Verdict | Evidence |
|---|-----------|---------|----------|
| 1 | Clicking a result opens the page of its meeting | VERIFIED | **Code:** `src/mnv/api.py:172-175` `_render_result` writes `<a href="{escape(meeting_href(meeting_id, start_seconds))}">` around the title. `src/mnv/web.py:53-55` `meeting_href` returns `/meetings/{quote(id, safe='')}#t-<s>`.<br>**Tests (re-run, PASSED):** `test_root_and_no_match_pages_have_no_links_and_each_result_has_one`, `test_result_link_opens_the_cited_line_of_its_meeting` (GET of the href path returns 200 with the right meeting), `test_result_link_quotes_and_escapes_the_meeting_id`. |
| 2 | On load the page is scrolled so the matched line is in view | VERIFIED | **Mechanism:** the URL fragment `#t-<s>` plus `id="t-<s>"` on the cited `li.utterance` (`web.py:71`). The browser scrolls by itself; no script runs. `scroll-margin-top: 1rem` is set (`web.py:24`).<br>**Server half (re-run, PASSED):** `test_result_link_opens_the_cited_line_of_its_meeting` and `test_scenario_result_opens_weekly_sync_at_00_01_02` show the fragment matches exactly one li with the right seconds and time.<br>**Browser half (carried forward from c3e1b8a; covered files unchanged):** the earlier Playwright screenshot at `#t-62` shows the 00:01:02 line at the top. `ui-check/15-long-meeting-target.png` shows line 90 of 120 at the top of the viewport.<br>**Scope:** a line that shares its whole second with an earlier line scrolls to the earlier line. See the override. |
| 3 | The matched line is visibly highlighted | VERIFIED | **Code:** `li.utterance:target { background: #fff3b0; outline: 2px solid #1a1a1a; outline-offset: 2px; }` at `web.py:25`.<br>**Test (re-run, PASSED):** `test_target_line_is_highlighted_and_kept_clear_of_the_top_edge`.<br>**Screenshots (carried forward):** each meeting screenshot in `ui-check/` shows the yellow highlight with a dark outline on the target line only.<br>**Scope:** same as criterion 2. A line that shares its second with an earlier line gets the earlier line highlighted. See the override. |
| 4 | Results pointing to different lines of the same meeting each land on their own line | VERIFIED for distinct seconds; PASSED (override) for the same-second edge | **Distinct seconds (re-run, PASSED):** `test_two_results_of_one_meeting_land_on_their_own_lines`. The query `verification link` gives weekly-sync results at 5 s and 181 s, with hrefs `#t-5` and `#t-181`. Each id appears exactly once, on the right Anna line. Screenshots `15-weekly-sync-t-5.png` and `15-weekly-sync-t-181.png` show two different highlighted lines.<br>**Same second (re-reproduced this run):** see "Same-second edge" below.<br>**Override:** SashaMarchuk accepted this edge in ticket 24 comment 13 (see frontmatter `overrides`). |

**Same-second edge.** The transcript is `[00:00:10] A: <131 words>` followed by `[00:00:10] B: zeppelin here`.
- `q=alpha zeppelin` returns hrefs `['/meetings/m#t-10', '/meetings/m#t-10']`. The page has ids `['t-10']` for these two lines.
- `q=zeppelin` returns `['/meetings/m#t-10']`. So even a single result for B lands on A's line.

Both cases have the same cause and the same precondition as the limitation the owner accepted. The single-result case is recorded as a verifier note in the override, so the owner can see it.

Owner decision from ticket comment 6: link to `/meetings/<id>` at the cited utterance, with one anchor per utterance, scroll and highlight, and no page rebuild. Only the link, the anchor id and two CSS rules were added.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | ROADMAP goal / WEB-003: a click lands on the cited line, highlighted and in view | VERIFIED | Criteria 1 to 3. The 00:01:02 scenario test was re-run and passed. |
| 2 | Ticket check 1: exact hrefs for `status page`, one link per result, following the link returns 200 | VERIFIED | `test_root_and_no_match_pages_have_no_links_and_each_result_has_one` and `test_result_link_opens_the_cited_line_of_its_meeting` pass. |
| 3 | Ticket check 2, server half: the fragment equals exactly one li id with matching seconds and time | VERIFIED | The same tests plus the scenario test pass. |
| 4 | Ticket check 2, browser half: the cited line is in view on a long page | VERIFIED | `15-long-meeting-target.png` and the earlier Playwright check, carried forward. The files they cover are byte-identical (same fingerprint). |
| 5 | Ticket check 3: highlight rule (background and outline) and scroll margin | VERIFIED | `test_target_line_is_highlighted_and_kept_clear_of_the_top_edge` passes; `web.py:24-25`. |
| 6 | Ticket check 4: two weekly-sync results at 5 s and 181 s land on their own lines | VERIFIED | `test_two_results_of_one_meeting_land_on_their_own_lines` passes. |
| 7 | WEB-003 scenario 00:01:02 (weekly-sync copy with filler) | VERIFIED | `test_scenario_result_opens_weekly_sync_at_00_01_02` passes. |
| 8 | The first utterance of each second gets the id, in transcript order, not clock order | VERIFIED | `test_first_utterance_of_each_second_gets_the_anchor` passes. |
| 9 | Result links keep result order | VERIFIED | Two tests compare href order with `/api/search` order. |
| 10 | Empty cases: root and no-match pages have no links; one-utterance and title-only meetings work | VERIFIED | Covered by the 54 passing web tests. |
| 11 | One anchor per distinct second on the three sample meetings | VERIFIED | `test_sample_meetings_have_one_anchor_per_distinct_second` (3 cases) is among the 54 passing tests. |
| 12 | The meeting id is quoted and escaped | VERIFIED | `test_result_link_quotes_and_escapes_the_meeting_id` passes. |
| 13 | The old WEB-001 no-links test is replaced, not weakened | VERIFIED | The tests have not changed since the previous report, which read the diff and confirmed this. |
| 14 | Nothing else changes; the plan gate is green | VERIFIED | The plan's guard `git diff --quiet "$(git merge-base origin/main HEAD)" -- pyproject.toml uv.lock openspec/ …` exits 0. The full suite has 293 passed and ruff is clean. |
| 15 | Ticket 24 criterion 4: results pointing to different lines of the same meeting each land on their own line | PASSED (override) | Distinct seconds are proven (truth 6). Same-second edge: Override: accepted as a known limitation, no fix and no follow-up ticket. Accepted by SashaMarchuk (ticket 24 comment 13, posted 2026-12-06T06:28:12Z); recorded 2026-12-06T06:31:59Z. |

**Score:** 15/15 truths verified (14 VERIFIED, 1 PASSED (override); 0 present but behavior-unverified).

### Prohibitions (test-tier)

| Prohibition | Enforcing tests | Disposition |
|-------------|-----------------|-------------|
| MUST NOT target or highlight a line other than the cited utterance | The `count('id="t-…"') == 1` checks in the link-follow and scenario tests; `li_ids` ordering in `test_first_utterance_of_each_second_gets_the_anchor`; one anchor per distinct second. All pass. | **Enforced and green**, using the plan's meaning of "cited": the first utterance of the cited second. The previous report flagged the same-second edge here. The owner resolved that flag explicitly in ticket 24 comment 13; it is covered by the override above, not dropped. |
| MUST NOT fetch anything or run code when following a link or showing the highlight | `"script" not in tags` in the highlight test; `startswith("/meetings/")` and `"://" not in href` in the quoted-id test; `test_meeting_page_loads_nothing_external` | Enforced, wired, green. |

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `src/mnv/web.py` | VERIFIED | `utterance_anchor` (l.48), `meeting_href` (l.53), the id on the first li of each second (l.71), the `:target` rule (l.25). api.py imports it (l.19). |
| `src/mnv/api.py` | VERIFIED | `_render_result` calls `meeting_href(result["meeting_id"], result["start_seconds"])` (l.172). |
| `tests/test_web.py` | VERIFIED | 5 WEB-003 tests, all pass. |
| `tests/test_web_meeting.py` | VERIFIED | 4 tests (6 cases), all pass. |
| `ui-check/15-long-meeting-target.png` (+3 others) | VERIFIED | Present; byte-identical to the previous report (same fingerprint). |

`gsd-tools verify.artifacts`: 5/5 passed (exit 0), re-run this time.

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| api.py `_render_result` | web.py `meeting_href` | import and call with meeting_id and start_seconds | WIRED |
| web.py `meeting_href` | web.py `render_meeting` | both use `utterance_anchor`, so the fragment and the id cannot drift apart | WIRED |
| tests/test_web.py | api.py | link-follow: read the href, GET its path, check the li with the fragment id | WIRED |

`gsd-tools verify.key-links`: 3/3 verified (exit 0), re-run this time. `verify.commits` for 53583db, 9368d3e, a487162, cb91381 and c3e1b8a: all valid.

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| result href | `meeting_id`, `start_seconds` | `result_fields` from the BM25 search hit (chunk start = first non-blank utterance) | yes | FLOWING |
| li id | `start_seconds` per utterance | API-002 meeting lookup from the transcript file | yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `uv run pytest -q` | `293 passed in 1.15s` | PASS |
| Lint | `uv run ruff check .` | `All checks passed!` | PASS |
| Web tests | `uv run pytest -q tests/test_web.py tests/test_web_meeting.py` | `54 passed in 0.41s` | PASS |
| Named criterion tests | `pytest -k "…" -rA` (7 tests for criteria 1 to 4) | `7 passed, 47 deselected` | PASS |
| Same-second, two results (own script) | `q=alpha zeppelin` on `[00:00:10] A: <131 words>` / `[00:00:10] B: zeppelin here` | hrefs `['/meetings/m#t-10', '/meetings/m#t-10']` | Accepted (override) |
| Same-second, one result (own script) | `q=zeppelin`, same transcript | `['/meetings/m#t-10']` (lands on A) | Accepted (override, same precondition) |
| Browser scroll and highlight | Playwright at `#t-62`, from the previous report | 00:01:02 line at the top, highlighted | Carried forward (inputs unchanged) |

### Probe Execution

No probes are declared, and the repository has no `scripts/*/tests/probe-*.sh`. Not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| WEB-003 | 15-01 | Results open the meeting at the cited time | SATISFIED | Truths 1 to 15. The owner accepted the same-second edge. REQUIREMENTS.md lists only WEB-003 for phase 15, so no requirement is orphaned. |
| PRC-001 (media) | 15-01 Task 3 | A UI PR shows a screenshot or a video | Repo evidence present | Four PNGs are in `ui-check/`. The PR description is a ship-step duty (see notes). |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | | No TBD, FIXME, XXX, TODO, HACK or PLACEHOLDER in the four changed files (grep re-run, no match) | | |
| `src/mnv/web.py` | 54 | WR-02: a meeting id made only of dots (`.` or `..`) gives a link the browser normalizes away from the meeting | Info | Unrealistic file names; declined in 15-REVIEW-FIX.md |

### Human Verification Required

None. The only previous item, the same-second collision, was resolved by the owner in ticket 24 comment 13 and is recorded as an override.

### Ship-step notes (not verification items)

1. **`origin/main` moved.** After `git fetch`, `origin/main` is at edc923c, the phase 16 merge (PR #32, PR media check). The branch no longer contains it: `git merge-base --is-ancestor origin/main HEAD` exits 1.
   - The previous report's claim that the branch contains `origin/main` is no longer true.
   - The merge base is still 363aa27, so the plan's guard is unaffected.
   - Upstream changes 20 files: the PR media check (`.github/pull_request_template.md`, `.github/scripts/check_pr_media.py`, `.github/workflows/pr-media.yml`), `CLAUDE.md`, two new tests (`tests/test_pr_media_check.py`, `tests/test_pr_media_workflow.py`) and planning files. It changes nothing in `src/` and none of this phase's files.
   - A trial `git merge-tree` conflicts only in `.planning/REQUIREMENTS.md`, `.planning/ROADMAP.md`, `.planning/STATE.md` and `.planning/state.json`.
   - Rebase or merge before opening the PR. The verifier did not change the branch.
2. **PRC-001 is now checked in CI on main** (phase 16). The PR description must embed a screenshot, for example `ui-check/15-long-meeting-target.png`, or the media check will fail.

### Decision Coverage

All 10 trackable CONTEXT.md decisions are honored. This is carried forward from c3e1b8a; CONTEXT.md and the covered files are unchanged.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_web.py | WEB-003 | 5 new (all pass) | 0 | No | Value / behavioral (link-follow) | OK |
| tests/test_web_meeting.py | WEB-003 | 4 new, 6 cases (all pass) | 0 | No | Value | OK |

**Disabled tests on requirements:** 0. **Circular patterns:** 0. **Insufficient assertions:** 0.

### Gaps Summary

No gaps and no human items, so the status is `passed`.
- The phase goal holds in the code. Result titles link to `/meetings/<id>#t-<s>`, the browser scrolls to the cited line, and the line is highlighted.
- The full suite (293 tests) and ruff are green. `src/` and `tests/` are unchanged since the previous report.
- Ticket 24 criteria 1 to 3 are met. Criterion 4 is met for every pair of lines at distinct seconds.
- The same-second edge is a PASSED (override). The owner accepted it in ticket 24 comment 13, with no fix and no follow-up ticket.
- Before shipping, rebase onto `origin/main` and put a screenshot in the PR description.

---

_Verified: 2026-12-06T06:31:59Z_
_Verifier: Claude (gsd-verifier)_
