# Phase 73 — Short help UI review

**Audited** 2026-12-27  
**Baseline** ONB-004 (short help) and terminal readability  
**Screenshots** No browser screens changed. The audit used live terminal output.  
**Interaction captures** Off

| Pillar | Score | Observation |
|---|---|---|
| Copywriting | 4/4 | The closing line gives a copyable command. README.md:9 also shows how to inspect one command. |
| Visuals | 4/4 | The usage line, options, command rows and closing hint form distinct blocks. See src/mnv/help_cli.py:16–29. |
| Color | N/A | The formatter emits plain text. The terminal controls colors. |
| Typography | N/A | The terminal controls font size and weight. |
| Spacing | 4/4 | Descriptions align within each view. The ten-character name field fits every current name. See src/mnv/help_cli.py:22. |
| Experience design | 4/4 | The hint led to the full list and the README example opened search options. A missing flag produced one recovery line. See src/mnv/cli.py:399. |

**Overall** 16/16 across applicable pillars. No priority fixes for the help views.

## Terminal evidence

Each invocation used `uv run --offline --frozen`.

| Command | Exit | Observed output |
|---|---|---|
| `mnv --help` | 0 | Eight rows followed by “Run mnv help --all to list the remaining commands.” |
| `mnv help --all` | 0 | 23 registered entries from `users` through `help`. |
| `mnv search --help` | 0 | Search query and limit options. |
| `mnv help` | 1 | `mnv: error: invalid help arguments. Run mnv help --all.` |

The short view includes preview text for `demo` and `doctor` under src/mnv/help_cli.py:7. Their handlers belong to separate phases. The full list reflects this checkout's registrations.

## Files audited

- `src/mnv/help_cli.py`, `src/mnv/cli.py`, `README.md`
- Phase plan and summary, OpenSpec proposal, design and onboarding spec

## mnv --help

```text
usage: mnv [-h] [--config FILE] COMMAND ...

Local search over meeting transcripts

options:
  -h, --help     show this help message and exit
  --config FILE  configuration file

commands:
    demo       try a sample meeting
    doctor     check your setup
    ingest     save transcript layers in DuckDB
    find       hybrid keyword and meaning search
    ask        answer a question with meeting citations
    show       print a meeting with utterance positions
    mcp        run the local MCP server over stdio
    serve      run the web app on this machine

Run mnv help --all to list the remaining commands.
```

## mnv help --all

```text
commands:
  users      manage catalog users
  teams      manage teams and their members
  grants     manage collection read grants
  keys       manage user API keys
  config     inspect configuration
  index      build and save a BM25 index
  ingest     save transcript layers in DuckDB
  search     search the saved index
  semantic   search transcript layers by meaning
  ask        answer a question with meeting citations
  find       hybrid keyword and meaning search
  show       print a meeting with utterance positions
  eval       evaluate retrieval, answers, summaries or extraction
  mcp        run the local MCP server over stdio
  sync       copy source files into the cache and record them
  add        register one transcript file
  build      route meetings and build one store per collection
  enrich     summarize stored meetings
  route      route every synced file and print each decision
  review     list held files or record a person's decision
  server     run the authenticated MCP service
  serve      run the web app on this machine
  help       list all commands
```
