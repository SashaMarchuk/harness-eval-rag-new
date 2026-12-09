# Phase 25 UI check

Pass. The branch diff against `ho/20261208-210303-43dedd` adds terminal help, results and errors through `src/mnv/cli.py` and `src/mnv/semantic.py`. No browser screen or page-serving module changed. Browser capture and visual styling scores do not apply.

The following observations came from the installed `.venv/bin/mnv` in a temporary working directory. In the table, DATA denotes the repository's sample transcript directory.

| Command | Exit | Observed output |
| --- | ---: | --- |
| `mnv semantic --help` | 0 | Listed the query, four layer choices, store and limit options. |
| `mnv semantic billing` before ingest | 1 | Empty stdout. One error on stderr directed the user to run `mnv ingest` first. |
| `mnv ingest DATA --embedder hash` | 0 | Listed three meetings and saved the local store. |
| `mnv semantic "batch job opened a connection per row" --layer utterance --limit 1` | 0 | One row, reproduced below. |
| `mnv semantic "status page" --layer meeting` | 0 | Three meetings. The incident retro ranked first at 0.403. Each row showed 00:00:00. |
| `mnv semantic "status page" --layer segment --limit 1` | 0 | The incident retro segment ranked first at 0.378, with time 00:00:04 and speakers Priya, Omar, Anna. |
| `mnv semantic billing` after ingest | 0 | Five ranked rows. Priya's utterance about double billing ranked first. |
| `mnv semantic billing --limit 21` | 2 | Empty stdout. Stderr showed usage and the allowed range of 1 to 20. |

```text
1	utterance	2026-11-17-incident-retro#u0002	0.680	00:00:13	Omar	The database ran out of connections. A new batch job opened a connection per row.
```
