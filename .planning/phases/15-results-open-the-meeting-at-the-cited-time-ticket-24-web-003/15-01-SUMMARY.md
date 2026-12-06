---
phase: 15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003
plan: 01
subsystem: web
tags: [fastapi, html, url-fragment, css-target, web-003]

requires:
  - phase: 12-14 (WEB-001 search page, WEB-002 meeting page, API-001, API-002)
    provides: search page, meeting page with li.utterance data-seconds, result fields
provides:
  - Each search result title links to /meetings/<quoted id>#t-<seconds>
  - The first utterance of each second on the meeting page carries id t-<seconds>
  - li.utterance:target highlight rule and scroll-margin-top, no script
  - Four PR screenshots under ui-check/
affects: [ship step for ticket 24]

actuals:
  tokens: 3700
  tasks: 3
  commits: 3
plan_head_before: 901d1d4ab4bac54e0c7524cfaf892d84dead9095
plan_head_after: a4871624722b3db8ab578ed78e70312f54e51112
commits: 3

tech-stack:
  added: []
  patterns:
    - "One helper pair (utterance_anchor, meeting_href) in web.py builds both the link fragment and the li id"
    - "Scroll and highlight come from the URL fragment and a CSS :target rule only"

key-files:
  created:
    - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-search-results.png
    - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-long-meeting-target.png
    - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-weekly-sync-t-5.png
    - .planning/phases/15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003/ui-check/15-weekly-sync-t-181.png
  modified:
    - src/mnv/web.py
    - src/mnv/api.py
    - tests/test_web.py
    - tests/test_web_meeting.py

key-decisions:
  - "D-03: link form is /meetings/<quote(id, safe='')>#t-<seconds>, built only in web.py"
  - "D-05: only the first utterance of each second in transcript order gets the id"
  - "D-06: highlight is a yellow background plus a dark outline on li.utterance:target"

requirements-completed: [WEB-003]

coverage:
  - id: D1
    description: "A result title links to its meeting page at the cited second, exact href, one link per result"
    requirement: WEB-003
    verification:
      - kind: unit
        ref: "tests/test_web.py#test_root_and_no_match_pages_have_no_links_and_each_result_has_one"
        status: pass
      - kind: unit
        ref: "tests/test_web.py#test_result_link_opens_the_cited_line_of_its_meeting"
        status: pass
    human_judgment: false
  - id: D2
    description: "The 00:01:02 weekly-sync scenario and two lines of one meeting land on their own lines"
    requirement: WEB-003
    verification:
      - kind: unit
        ref: "tests/test_web.py#test_scenario_result_opens_weekly_sync_at_00_01_02"
        status: pass
      - kind: unit
        ref: "tests/test_web.py#test_two_results_of_one_meeting_land_on_their_own_lines"
        status: pass
    human_judgment: false
  - id: D3
    description: "Anchor rules: first of each second, one per distinct second, single and title-only meetings, quoted id"
    requirement: WEB-003
    verification:
      - kind: unit
        ref: "tests/test_web_meeting.py#test_first_utterance_of_each_second_gets_the_anchor"
        status: pass
      - kind: unit
        ref: "tests/test_web.py#test_result_link_quotes_and_escapes_the_meeting_id"
        status: pass
    human_judgment: false
  - id: D4
    description: "In a real browser the cited line is scrolled into view and visibly highlighted"
    requirement: WEB-003
    verification:
      - kind: automated_ui
        ref: "playwright:ui-check/15-long-meeting-target.png"
        status: pass
    human_judgment: true
    rationale: "The scroll is browser fragment navigation; the tests prove only the id and the rule. The screenshots were checked by eye by the executor."

duration: 25min
completed: 2026-12-06
status: complete
---

# Phase 15 Plan 01: Results open the meeting at the cited time Summary

**Search result titles link to `/meetings/<id>#t-<seconds>`; the meeting page puts an id on the first utterance of each second and highlights it with a CSS `:target` rule, so a click lands on the cited line with no script.**

## Performance

- **Duration:** about 25 min
- **Tasks:** 3 of 3
- **Files:** 4 source and test files changed, 4 PNG files added

## Accomplishments

- `src/mnv/web.py`: `ANCHOR_PREFIX`, `utterance_anchor`, `meeting_href` (the one place that builds the `t-<seconds>` anchor and the link), `id` on the first utterance of each second in `render_meeting`, and the `li.utterance:target` rule (yellow background, 2px dark outline) with `scroll-margin-top: 1rem` on `li.utterance`. No script, no external resource, no import from the mnv package.
- `src/mnv/api.py`: `_render_result` wraps the escaped title in one link built by `meeting_href` and escaped with `quote=True`. Nothing else in api.py changed.
- The meeting id is percent-encoded with `quote(id, safe="")`, so a stem like `a b#c%d?e<i>&"y` gives `/meetings/a%20b%23c%25d%3Fe%3Ci%3E%26%22y#t-1` and the path returns 200.
- WEB-001 test `test_results_have_no_links` was replaced, not weakened. WEB-003 reverses its premise. The replacement `test_root_and_no_match_pages_have_no_links_and_each_result_has_one` keeps zero links on the root page, adds zero links on the no-match page, and asserts exactly one link per result with exact literal hrefs in result order.
- Tests: 45 web tests after Task 1, 54 after Task 2. Full suite 293 passed, 0 failed (283 before the plan). `uv run ruff check .` prints All checks passed!

## Task Commits

1. Task 1 (tracer): `53583db` feat(15-01): result titles link to the meeting at the cited line, which carries the anchor and highlight
2. Task 2: `9368d3e` test(15-01): prove the 00:01:02 scenario, two lines of one meeting, anchor rules and a quoted meeting id
3. Task 3: `a487162` docs(15-01): add PR screenshots of the highlighted cited line in view

Tracer gate: the Task 1 `<verify>` (2 passed, 45 web passed, 80 web plus API passed, ruff green) was run again before expansion and passed.

## Task 2 tests that passed on the first run

All seven new tests passed on the first run (three in tests/test_web.py, four in tests/test_web_meeting.py, 9 cases with the 3-way parametrization). No product code changed in Task 2. The file system accepted the quoted file name `a b#c%d?e<i>&"y.txt`, so the test uses the planned name.

## Screenshots (PR media, PRC-001, D-10)

Pages are real app output from TestClient, saved in the scratchpad folder outside the repository (script `make_pages.py`, not committed). Long meeting: `long-standup.txt`, 120 lines, one every 20 seconds, only line 90 holds `zeppelin`. The script printed `href /meetings/long-standup#t-1800 time 00:30:00 position [90]`.

Command shape for each shot (viewport 900x700, Chrome channel, no install):

```
playwright screenshot --channel chrome --viewport-size "900,700" --wait-for-timeout 500 "file://<saved html>#<fragment>" <png>
```

| File | URL fragment | What it shows (checked by eye) |
|------|--------------|--------------------------------|
| ui-check/15-search-results.png | none (q=verification link) | Two results, both titles shown as blue underlined links, with speaker Anna and times 00:00:05 and 00:03:01 |
| ui-check/15-long-meeting-target.png | #t-1800 | The 00:30:00 S0 line (update 90, ends with zeppelin) at the top of the 700 px viewport with a yellow background and a dark outline. Its position is 90, far beyond the first screen (above 15). Its time equals the printed result time 00:30:00 |
| ui-check/15-weekly-sync-t-5.png | #t-5 | The 00:00:05 Anna line highlighted, the others plain |
| ui-check/15-weekly-sync-t-181.png | #t-181 | The 00:03:01 Anna line highlighted, a different line from the first shot |

All four PNG files are larger than 10000 bytes (45 to 165 KB). The ship step can attach them to the PR.

## Deviations from Plan

None - plan executed exactly as written.

Process note: to keep the commit per task, the three Task 2 tests in tests/test_web.py were held back until after the Task 1 commit, so the Task 1 gate counted 45 and 284 as the plan states.

## Unchanged files

`git diff --quiet "$(git merge-base origin/main HEAD)" -- pyproject.toml uv.lock openspec/ src/mnv/search.py src/mnv/index.py src/mnv/chunking.py src/mnv/ingest.py src/mnv/cli.py tests/test_api.py tests/test_api_meeting.py` exits 0. `git status --porcelain -- pyproject.toml uv.lock` prints nothing. Result fields, ranking, the JSON API and the routes are untouched.

## Flagged assumptions

- A1: local `main` is stale in this worktree; the guard uses `git merge-base origin/main HEAD` (363aa27). Held.
- A2: the browser scrolls to the fragment target and applies `:target`. Proven again on the real pages by the screenshots.
- A3: the Playwright CLI and Google Chrome are tools already on the machine, not project dependencies. Nothing was installed or added to the repository.
- A4: an id with a slash cannot route, but a file stem never holds a slash. No real result is affected.

## Known Stubs

None.

## Threat Flags

None. T-15-01 and T-15-02 are mitigated and proven by `test_result_link_quotes_and_escapes_the_meeting_id`; T-15-03 by `test_sample_meetings_have_one_anchor_per_distinct_second`; T-15-05: the screenshots show the page viewport only, from sample data and a generated meeting.

## Self-Check: PASSED

- Files found: src/mnv/web.py, src/mnv/api.py, tests/test_web.py, tests/test_web_meeting.py, the four PNG files.
- Commits found: 53583db, 9368d3e, a487162.
- Final gate: `uv run pytest` 293 passed; `uv run ruff check .` All checks passed!
