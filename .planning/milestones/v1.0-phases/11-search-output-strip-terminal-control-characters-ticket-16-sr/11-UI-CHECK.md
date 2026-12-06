# Phase 11 UI check (ticket 16, strip terminal control characters)

Result: pass. No UI change: no screen, web page or browser view changed.

## Why no screen check
The diff against ho/20261205-234912-2136b5 touches only `src/mnv/cli.py`, `src/mnv/search.py`, tests and `.planning/` files.
Ticket 16's own code change is `strip_control_chars` in `src/mnv/search.py` (commit 346b901). It changes only the terminal text of `mnv search`.
The repo has no web page yet (no FastAPI, no HTML templates). So `/gsd-ui-review` and a browser check do not apply.
This matches the phase 10 UI check (10-UI-CHECK.md).

## Terminal check (as a user would use it)
Run in a scratch copy of `data/`, so no `index/` was written in the repo.
An extra transcript was added: file name `2026-11-20-evil<U+009B>x.txt`, content (printf escapes):
`[00:00:07] \033[31mMal\x7flory\033[0m: the \033]0;pwned\007zebrafish \xc2\x9b2Jalert\tmessage`
It holds ESC (CSI and OSC), BEL, DEL, C1 CSI (U+009B) and a tab.

```
$ mnv index data
meetings: 4
chunks: 5
saved: index/index.json
exit=0
$ mnv search zebrafish > out.txt; cat -v out.txt
1. 2026-11-20-evil x,  [31mMal lory [0m, 00:00:07
   the  ]0;pwned zebrafish  2Jalert message
exit=0
control chars in out.txt (except line breaks): []
$ mnv search "database connections outage"
1. 2026-11-17-incident-retro, Priya, 00:00:04
   This is the retro for the outage on November 15th. The API was down for 47 minutes. The database ran out of connections. A new batch job opened a connection...
exit=0
$ mnv search zzqqxx
no matches found
exit=0
```

Each control character became one space. The printable rest of a sequence (`[31m`) still shows, as the ticket's assumptions allow.
Normal search output and the no-match message are unchanged from phase 10.

A first try put a raw `\x9b` byte (invalid UTF-8) in the file. `mnv index` refused it with `invalid transcript data`, exit 1.
That is existing ingest behaviour and a fault in the fixture, not in this change.

## Suite
- `uv run pytest -q`: 158 passed
- `uv run ruff check .`: All checks passed!
