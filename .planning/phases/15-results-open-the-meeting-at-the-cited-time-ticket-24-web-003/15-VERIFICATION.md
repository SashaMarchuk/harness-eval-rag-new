---
phase: 15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003
verified: 2026-12-06T06:25:54Z
status: human_needed
score: 14/15 must-haves verified (1 UNCERTAIN: ticket criterion 4 same-second case, owner decision)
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
overrides_applied: 0
human_verification:
  - test: "Decide whether the same-second collision (review finding WR-03, CONTEXT 'Deferred Ideas') is accepted for WEB-003 / ticket 24 criterion 4, or needs a new ticket."
    expected: "Owner either accepts the limitation (add the override below to this file) or files a ticket to carry utterance identity in API-001 results."
    why_human: "Reproduced: transcript m.txt with '[00:00:10] A: <130 words>' then '[00:00:10] B: zeppelin here'. GET /?q=alpha zeppelin returns two results (A at 10 s, B at 10 s) and both hrefs are /meetings/m#t-10, so B's result lands on A's line. The deferral and the WR-03 decline were made inside the pipeline; no owner acceptance is on record. A fix needs utterance identity in API-001 results, which the ticket brief puts out of scope. Only the owner can choose."
decision_coverage:
  honored: 10
  total: 10
  not_honored: []
---

# Phase 15: Results open the meeting at the cited time (ticket 24, WEB-003) Verification Report

**Phase Goal:** A person who clicks a search result lands on the cited line of that meeting, highlighted and in view. Requirement: WEB-003.
**Verified:** 2026-12-06T06:25:54Z
**Status:** human_needed
**Re-verification:** No (initial verification)

WEB-003 text (openspec/changes/add-web-ui/specs/web/spec.md) was read, plus proposal.md and the PRC-001 spec. design.md does not exist for this change.

## Ticket 24 acceptance criteria

| # | Criterion | Verdict | Evidence |
|---|-----------|---------|----------|
| 1 | Clicking a result opens `/meetings/<id>` | VERIFIED | `src/mnv/api.py` `_render_result` wraps the title in `<a href="{escape(meeting_href(meeting_id, start_seconds))}">`. `src/mnv/web.py` `meeting_href` returns `/meetings/{quote(id, safe='')}#t-<s>`. Tests: `test_root_and_no_match_pages_have_no_links_and_each_result_has_one` (exact hrefs, one link per result, owned by its own `li.result`), `test_result_link_opens_the_cited_line_of_its_meeting` (GET of the href path returns 200 with the incident retro page), `test_result_link_quotes_and_escapes_the_meeting_id` (id `a b#c%d?e<i>&"y` gives an exact percent-encoded href that routes to 200). |
| 2 | On load the cited utterance is in view | VERIFIED | Mechanism: URL fragment `#t-<s>` plus `id="t-<s>"` on the cited `li.utterance` (browser fragment navigation, no script), `scroll-margin-top: 1rem`. Server half tested: the fragment matches exactly one li with matching `data-seconds` and time (`test_result_link_opens_the_cited_line_of_its_meeting`, `test_scenario_result_opens_weekly_sync_at_00_01_02`). Browser half observed by this verifier: own Playwright run (Chrome, viewport 700x260) of the real app page for the WEB-003 scenario at `#t-62` shows the 00:01:02 Marco line at the top of the viewport; the clipped filler line above it proves the page scrolled. Committed `ui-check/15-long-meeting-target.png` shows line 90 of 120 (00:30:00) at the top of a 900x700 viewport. |
| 3 | The matched line is visibly highlighted | VERIFIED | `li.utterance:target { background: #fff3b0; outline: 2px solid #1a1a1a; ... }` in `web.py` `_STYLE`. Test: `test_target_line_is_highlighted_and_kept_clear_of_the_top_edge` (background and outline in the rule, scroll margin, no script). Seen in all three meeting screenshots and in the verifier's own screenshot: yellow background with a dark outline on the target line only. |
| 4 | Results at different lines of one meeting land on their own lines | UNCERTAIN (WARNING, owner decision) | `test_two_results_of_one_meeting_land_on_their_own_lines`: `verification link` gives weekly-sync results at 5 s and 181 s, hrefs `#t-5` and `#t-181`, each id exactly once on the right Anna line. Screenshots `15-weekly-sync-t-5.png` and `15-weekly-sync-t-181.png` show two different highlighted lines. Limitation reproduced (see Human Verification 1): two chunks that start in the same whole second link to the same `#t-<s>`, so the second lands on the first's line. Physically unlikely (needs 120+ words spoken inside one second), and deferred by D-05 / WR-03, but not accepted by the owner on record. Holds for every result pair at distinct seconds. |

Owner decision (ticket comment 6): link to `/meetings/<id>` at the cited utterance, anchor per utterance, scroll and highlight, no page rebuild.
- Only the link, the anchor id and two CSS rules were added. The `src/` diff for the phase is 8 lines in `api.py` and about 50 in `web.py`.
- The unchanged-files guard `git diff --quiet "$(git merge-base origin/main HEAD)" -- pyproject.toml uv.lock openspec/ src/mnv/search.py src/mnv/index.py src/mnv/chunking.py src/mnv/ingest.py src/mnv/cli.py tests/test_api.py tests/test_api_meeting.py` exits 0.
- The branch contains `origin/main` (`git merge-base --is-ancestor` exits 0).
- PRC-001 evidence exists in the repo: four PNGs in `ui-check/` (45 to 165 KB). The verifier opened each one and confirmed it shows what the SUMMARY claims.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | ROADMAP goal / WEB-003: a click lands on the cited line, highlighted and in view | VERIFIED | Criteria 1 to 3 above; scenario 00:01:02 tested and screenshotted by the verifier |
| 2 | Ticket check 1: exact hrefs for `status page`, one link per result, link-follow 200 | VERIFIED | `test_root_and_no_match_pages_have_no_links_and_each_result_has_one`, `test_result_link_opens_the_cited_line_of_its_meeting` pass |
| 3 | Ticket check 2, server half: the fragment equals exactly one li id with matching seconds and time | VERIFIED | Same tests plus the scenario test |
| 4 | Ticket check 2, browser half: the cited line is in view on a long page | VERIFIED | `15-long-meeting-target.png` viewed; verifier's own Playwright screenshot of `#t-62` |
| 5 | Ticket check 3: highlight rule (background and outline) and scroll margin | VERIFIED | `test_target_line_is_highlighted_and_kept_clear_of_the_top_edge`; screenshots |
| 6 | Ticket check 4: two weekly-sync results at 5 s and 181 s land on their own lines | VERIFIED | `test_two_results_of_one_meeting_land_on_their_own_lines`; two screenshots |
| 7 | WEB-003 scenario 00:01:02 (weekly-sync copy with filler) | VERIFIED | `test_scenario_result_opens_weekly_sync_at_00_01_02`; re-run independently by the verifier, href `/meetings/2026-11-03-weekly-sync#t-62` |
| 8 | First utterance of each second gets the id; transcript order, not clock order | VERIFIED | `test_first_utterance_of_each_second_gets_the_anchor` (ids `t-10, None, t-5, None, t-20`) |
| 9 | Result links keep result order | VERIFIED | href order is compared with `/api/search` order in two tests |
| 10 | Empty cases: root and no-match pages have no links; one-utterance and title-only meetings | VERIFIED | `test_root_and_no_match...`, `test_single_utterance_and_title_only_meetings` |
| 11 | One anchor per distinct second on the three sample meetings | VERIFIED | `test_sample_meetings_have_one_anchor_per_distinct_second` (3 cases) |
| 12 | The meeting id is quoted and escaped | VERIFIED | `test_result_link_quotes_and_escapes_the_meeting_id` |
| 13 | The old WEB-001 no-links test is replaced, not weakened | VERIFIED | The replacement keeps zero links on root, adds the no-match page and exact per-result hrefs (diff read) |
| 14 | Nothing else changes; the plan gate is green | VERIFIED | Guard exits 0; 54 web tests pass; 293 pass in the full suite; ruff is clean |
| 15 | Ticket 24 criterion 4: results pointing to different lines of the same meeting each land on their own line | ? UNCERTAIN | Distinct seconds: proven (truth 6). Same second: reproduced counterexample, both results link to `/meetings/m#t-10` and land on A's line. Owner must accept (override below) or file a ticket. |

**Score:** 14/15 truths verified (0 present, behavior-unverified; 1 UNCERTAIN). Truth 15 waits for an owner decision.

### Prohibitions (test-tier)

| Prohibition | Enforcing tests | Disposition |
|-------------|-----------------|-------------|
| MUST NOT target or highlight a line other than the cited utterance | `count('id="t-…"') == 1` checks in the link-follow and scenario tests; `li_ids` ordering in `test_first_utterance_of_each_second_gets_the_anchor`; one anchor per distinct second | Enforced as the plan defines "cited" (the first utterance of the cited second). Flagged: the same-second repro shows a second chunk's result targets an earlier line. Human item 1. |
| MUST NOT fetch anything or run code when following a link or showing the highlight | `"script" not in tags` in `test_target_line_is_highlighted...`; `startswith("/meetings/")` and `"://" not in href` in the quoted-id test; the existing `test_meeting_page_loads_nothing_external` still passes | Enforced, wired, green |

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `src/mnv/web.py` | VERIFIED | `utterance_anchor`, `meeting_href`, id on the first li of each second, `:target` rule. Imported by api.py. |
| `src/mnv/api.py` | VERIFIED | `_render_result` calls `meeting_href(result["meeting_id"], result["start_seconds"])` |
| `tests/test_web.py` | VERIFIED | `PageParser.links` with an owner per result; 5 WEB-003 tests |
| `tests/test_web_meeting.py` | VERIFIED | 4 tests (6 cases) |
| `ui-check/15-long-meeting-target.png` (+3 others) | VERIFIED | Opened and inspected |

`gsd-tools verify.artifacts`: 5/5 passed (exit 0).

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| api.py `_render_result` | web.py `meeting_href` | import and call with meeting_id and start_seconds | WIRED |
| web.py `meeting_href` | web.py `render_meeting` | both use `utterance_anchor`, so the fragment and the id cannot drift apart | WIRED |
| tests/test_web.py | api.py | link-follow: read the href, GET its path, check the li with the fragment id | WIRED |

`gsd-tools verify.key-links`: 3/3 verified (exit 0). `verify.commits` for 53583db, 9368d3e, a487162 and cb91381: all valid.

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| result href | `meeting_id`, `start_seconds` | `result_fields` from the BM25 search hit (chunk start = first non-blank utterance) | yes | FLOWING |
| li id | `start_seconds` per utterance | API-002 meeting lookup from the transcript file | yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `uv run pytest -q` | `293 passed in 1.30s` | PASS |
| Lint | `uv run ruff check .` | `All checks passed!` | PASS |
| Web tests | `uv run pytest -q tests/test_web.py tests/test_web_meeting.py` | `54 passed` | PASS |
| Scenario end-to-end (own script) | TestClient on a filler copy of the weekly sync, `q=expired` | href `/meetings/2026-11-03-weekly-sync#t-62` | PASS |
| Scroll and highlight in a real browser | `playwright screenshot --channel chrome --viewport-size "700,260" "file://…/weekly.html#t-62"` | 00:01:02 Marco line at the top, highlighted, the page scrolled | PASS |
| Same-second collision (own script) | `q=alpha zeppelin` on `[00:00:10] A: <130 words>` / `[00:00:10] B: zeppelin here` | `[('A', 10), ('B', 10)]`, hrefs `['/meetings/m#t-10', '/meetings/m#t-10']` | FLAGGED (human item 1) |

### Probe Execution

No probes declared; no `scripts/*/tests/probe-*.sh` in the repository. Not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| WEB-003 | 15-01 | Results open the meeting at the cited time | SATISFIED (same-second edge flagged) | Truths 1 to 14; REQUIREMENTS.md lists only WEB-003 for phase 15, so no requirement is orphaned |
| PRC-001 (media) | 15-01 Task 3 | The UI PR shows a screenshot or a video | Repo evidence present | 4 PNGs in `ui-check/`. Putting one in the PR description is a ship-step duty (no PR exists yet); it is not a phase gap and not a human-verification item. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | | No TBD, FIXME, XXX or TODO in the four changed files; no stubs | | |
| `src/mnv/web.py` | 54 | WR-02: a dot-only meeting id (`.` or `..` file stem) gives a link that the browser normalizes away from the meeting | Info | Unrealistic file names; declined in 15-REVIEW-FIX.md |

### Human Verification Required

### 1. Same-second collision (ticket criterion 4, WR-03)

**Test:** Index a transcript with `[00:00:10] A: <130 words>` followed by `[00:00:10] B: zeppelin here`, then search `alpha zeppelin`.
**Expected (today):** Two results, both linking to `/meetings/m#t-10`. B's result lands on A's line.
**Why human:** The CONTEXT deferred this and WR-03 was declined, but the owner has not accepted it. A fix needs utterance identity in API-001 results, which the ticket puts out of scope. To accept the limitation, add this to the frontmatter:

```yaml
overrides:
  - must_have: "Results pointing to different lines of the same meeting each land on their own line"
    reason: "Holds whenever the cited lines start in different whole seconds. Two chunks can only start in the same second if 120+ words are spoken within one second. A fix needs utterance identity in API-001 results, which ticket 24 puts out of scope (D-03, D-05)."
    accepted_by: "{owner}"
    accepted_at: "{ISO timestamp}"
```

### Ship-step note (not a verification item)

PRC-001 asks for media in the PR description. Attach `ui-check/15-long-meeting-target.png` (and optionally the other three) when the PR is opened.

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts (10/10, `check.decision-coverage-verify`).

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| tests/test_web.py | WEB-003 | 5 new (all pass) | 0 | No (file writes are input transcripts; expected hrefs and markup are hand-written literals) | Value / behavioral (link-follow) | OK |
| tests/test_web_meeting.py | WEB-003 | 4 new, 6 cases (all pass) | 0 | No | Value | OK |

**Disabled tests on requirements:** 0. **Circular patterns detected:** 0. **Insufficient assertions:** 0.

### Gaps Summary

No blocking gaps. The phase goal holds in the code: result titles link to `/meetings/<id>#t-<s>`, the page scrolls to the cited line, and the line is highlighted. Tests and screenshots, including one made independently by this verifier, prove it. The plan's must-haves, artifacts and key links all pass. The full suite (293) and ruff are green. Status is `human_needed` for one reason: the same-second collision is a reproduced edge case of ticket criterion 4, and only the owner can accept it or ask for a fix. PRC-001 media must also go into the PR description at ship time; that is a ship-step note, not a gap.

---

_Verified: 2026-12-06T06:25:54Z_
_Verifier: Claude (gsd-verifier)_
