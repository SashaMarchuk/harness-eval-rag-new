# Phase 10 UI check (ticket 6, SRCH-001)

Result: pass. No UI change: no screen, web page or browser view changed.

## Why no screen check
The diff against ho/20261205-234912-2136b5 touches only `src/mnv/cli.py`, `src/mnv/search.py`, tests and `.planning/` files.
The change adds the terminal command `mnv search`. The repo has no web page yet (no FastAPI, no HTML templates).
So `/gsd-ui-review` and a browser check do not apply.

## Terminal check (as a user would use it)
Run in a scratch copy of `data/`, so no `index/` was written in the repo.

```
$ mnv search "x" (no index)
mnv: error: no index at index/index.json; build it first with: mnv index <folder>
exit=1
$ mnv index data
meetings: 3
chunks: 4
saved: index/index.json
exit=0
$ mnv search "database connections outage"
1. 2026-11-17-incident-retro, Priya, 00:00:04
   This is the retro for the outage on November 15th. The API was down for 47 minutes. The database ran out of connections. A new batch job opened a connection...
exit=0
$ mnv search "zzqqxx"
no matches found
exit=0
$ mnv search --help
usage: mnv search [-h] query

positional arguments:
  query       words to search for

options:
  -h, --help  show this help message and exit
exit=0
```
