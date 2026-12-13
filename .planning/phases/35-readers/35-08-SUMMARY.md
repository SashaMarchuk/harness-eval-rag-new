---
phase: 35-readers
plan: "08"
status: complete
subsystem: web
tags: [ing-002, prc-001, screenshots, pr-media]

requires:
  - phase: 35-05
    provides: "index on read_transcript (speakerless cue kept as Unknown, untimed utterances)"
  - phase: 35-07
    provides: "final reader code (six readers, thin wrappers)"
provides:
  - ".planning/phases/35-readers/ui-check/35-search-unknown-time.png: search page with Unknown and --:--:--"
  - ".planning/phases/35-readers/ui-check/35-meeting-untimed.png: meeting page with untimed, speakerless utterances"
  - ".planning/phases/35-readers/ui-check/35-meeting-speakerless-timed.png: meeting page with a speakerless timed cue"
  - "PR media section with three Markdown image links that pass check_pr_media.has_media"
affects: [phase-35-pr]

actuals:
  tokens: 1865   # chars/4 over this SUMMARY; the three PNG files are binary and carry no text
  tasks: 2
  commits: 2     # rev-list ebfacf2..6620e9c, measured before the SUMMARY commit
plan_head_before: ebfacf2a04ebe08140bd73229520fe2ab59c71f3
plan_head_after: 6620e9c16a59f0b98846a6f4d77ff0638804c615

tech-stack:
  added: []
  patterns:
    - "PRC-001 capture: synthetic transcripts in a mktemp folder, mnv index there, mnv serve on 127.0.0.1 and a free port, a curl content check, then playwright screenshot; a trap stops the server by its process ID"

key-files:
  created:
    - .planning/phases/35-readers/ui-check/35-search-unknown-time.png
    - .planning/phases/35-readers/ui-check/35-meeting-untimed.png
    - .planning/phases/35-readers/ui-check/35-meeting-speakerless-timed.png
  modified: []

key-decisions:
  - "35-D22 implemented: PRC-001 screenshots live in .planning/phases/35-readers/ui-check/ and the PR links them as images on the PR branch"
  - "35-08: the meeting-page must-have needs two images, because the untimed lines (notes) and the speakerless timed cue (retro) are on different meeting pages"

duration: 3min
completed: 2026-12-13
---

# Phase 35 Plan 08: PRC-001 screenshots of the ING-002 display Summary

**Three headless-Chrome screenshots from a synthetic index show speakerless lines as `Unknown` and untimed lines as `--:--:--` on the search page and on both meeting pages.**

## PR media

![Search page: a speakerless WebVTT result shows Unknown and 00:00:05, and an untimed TXT result shows Unknown and --:--:--](.planning/phases/35-readers/ui-check/35-search-unknown-time.png)

![Meeting page for an untimed TXT transcript: each line shows --:--:-- and Unknown](.planning/phases/35-readers/ui-check/35-meeting-untimed.png)

![Meeting page for a WebVTT transcript: a cue with no voice tag shows Unknown with its time 00:00:05](.planning/phases/35-readers/ui-check/35-meeting-speakerless-timed.png)

The images use synthetic transcripts only. No real meeting, person or local path appears in them.

`check_pr_media.has_media` returns `True` for the first link alone, and `check(["src/mnv/web.py"], body)` returns `[]`.

## Performance

- **Duration:** about 3 min
- **Started:** 2026-12-13T18:06:09Z
- **Completed:** 2026-12-13T18:09Z
- **Tasks:** 2
- **Files created:** 3 (PNG)

## Accomplishments

- The search page for `billing` shows two results. `retro` shows `Unknown 00:00:05` and `notes` shows `Unknown --:--:--`.
- The `notes` meeting page shows two untimed lines, each with `--:--:--` and **Unknown**.
- The `retro` meeting page shows the speakerless cue as `00:00:05` **Unknown**, next to the tagged cue `00:00:09` **Dana**.

## Synthetic data

The script made these files in a new `mktemp -d` folder outside the repository. It removed the folder on exit.

- `transcripts/retro.vtt`: `WEBVTT`, a cue `00:00:05.000 --> 00:00:08.000` "Billing alert fired twice overnight" with no voice tag, and a cue `00:00:09.000 --> 00:00:12.000` `<v Dana>Billing fix ships today`.
- `transcripts/notes.txt`: two paragraphs about a billing review, separated by a blank line, with no speakers and no times.

`mnv index transcripts` printed `meetings: 2`, `chunks: 2` and `saved: index/index.json`. It wrote into the temporary folder.

## Curl checks before each screenshot

`grep -c` counts lines. The page HTML is mostly on one line, so a count of 1 can stand for more than one match.

Task 1 (port 62586, server process 921):
- `curl http://127.0.0.1:62586/?q=billing -> HTTP 200`
- `grep -c 'Unknown' = 1`, `grep -c '--:--:--' = 1`

Task 2 (port 62631, server process 99702):
- `curl http://127.0.0.1:62631/meetings/retro -> HTTP 200`
- `grep -c 'Unknown' = 1`, `grep -c '00:00:05' = 1`
- `curl http://127.0.0.1:62631/meetings/notes -> HTTP 200`
- `grep -c '--:--:--' = 2`, `grep -c 'Unknown' = 2`

After each run, `lsof` found no listener on the port and `ps -p <pid>` found no process.

## Task Commits

1. **Task 1: Search page screenshot** - `e727fa4` (docs)
2. **Task 2: Meeting page screenshots** - `6620e9c` (docs)

## Files Created/Modified

- `.planning/phases/35-readers/ui-check/35-search-unknown-time.png`: 34,085 bytes, PNG signature OK
- `.planning/phases/35-readers/ui-check/35-meeting-untimed.png`: 19,716 bytes, PNG signature OK
- `.planning/phases/35-readers/ui-check/35-meeting-speakerless-timed.png`: 15,144 bytes, PNG signature OK

## Decisions Made

- The meeting-page must-have is covered by two images together. No single page holds both the untimed lines and the speakerless timed cue. Neither image claims to show both.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The installed Chrome replaced Playwright's bundled browser**
- **Found during:** Task 1
- **Issue:** `playwright screenshot` failed. The bundled headless shell is missing from `~/Library/Caches/ms-playwright/`.
- **Fix:** I added `--channel chrome`, so Playwright drives the Google Chrome already on the machine. 35-RESEARCH.md lists Chrome as available. Nothing was installed or downloaded.
- **Files modified:** none in the repository (the capture script is in the session scratchpad)
- **Commit:** e727fa4

**2. [Rule 2 - Missing critical] Third screenshot for the speakerless timed cue**
- **Found during:** Task 2
- **Issue:** A must-have needs an image of a speakerless timed cue showing `Unknown` and its time. The plan captures only `/meetings/notes`, which has no timed cue.
- **Fix:** The same server run also captured `/meetings/retro` into `35-meeting-speakerless-timed.png`, right after its curl check. The plan now adds three PNG files. Its `files_modified` list and `<verification>` line name two.
- **Files modified:** `.planning/phases/35-readers/ui-check/35-meeting-speakerless-timed.png`
- **Commit:** 6620e9c

## Issues Encountered

- Each run printed one `curl: (7) Failed to connect` line. It came from the first try of the start-up wait loop, before the server was listening. The next try passed.
- GitHub renders a relative image path in a PR description against the PR page URL, so these images may appear as broken pictures there. The PR media check still passes. If the ship step wants the images to render, it can link them as `https://github.com/<owner>/<repo>/blob/<branch>/<path>?raw=true`.
- The project root guard (`pin.sh`) printed `FATAL` once, in Task 1. I had run it from the session scratchpad folder, which is not a git checkout. The command chain stopped at the guard, so nothing was written in that call. Every later guard run was from the worktree and passed.
- `state.update-progress` skipped its update because STATE.md has no `Progress:` line in its body. The frontmatter progress was updated by `state.advance-plan`.

## Closing checks

- `uv run --offline --frozen pytest -q tests/test_no_local_paths.py`: `2 passed in 0.09s` before this SUMMARY existed, and `2 passed in 0.10s` with it
- `uv run --offline --frozen ruff check .`: `All checks passed!`

## User Setup Required

None.

## Next Phase Readiness

- The phase PR can copy the "PR media" section into its description.
- No code changed in this plan.

## Self-Check: PASSED

- FOUND: the three PNG files under `.planning/phases/35-readers/ui-check/`
- FOUND: commits `e727fa4` and `6620e9c` on HEAD
