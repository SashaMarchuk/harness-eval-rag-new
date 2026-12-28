# Phase 71 — Doctor UI review

**Audited** 2026-12-27
**Baseline** ONB-002 (Doctor) and the six GSD review pillars.
**Screenshots** No browser screen changed. The review used terminal text.
**Interaction captures** off

## Pillar scores

| Pillar | Score | Finding |
|---|---|---|
| Copywriting | 4/4 | The unknown-key message identified the exact field. The help text explained the offline flag. |
| Visuals | 4/4 | Each status appeared first. The suggested action immediately followed the warning or failure. |
| Color | 4/4 | Plain text distinguished all three states without relying on color. |
| Typography | 4/4 | The command used the terminal font and readable words for every status. |
| Spacing | 4/4 | Each status and action occupied a separate line with a single space after its label. |
| Experience design | 4/4 | The offline run succeeded with a warning. The invalid configuration returned a failure and a specific correction. |

**Overall** 24/24 for the terminal interaction. Browser breakpoints, font sizes, color ratios and controls fall outside this change.

## Priority fixes

No blockers or warnings found.

## Observations

I used a temporary folder with one synthetic transcript. I ran `mnv ingest sample.txt --embedder hash` and then `mnv doctor --offline`. Both exited 0. The Doctor command wrote nothing to stderr.

```text
ok configuration
warn data folder
fix: Run mnv sync after configuring sources to create .mnv.
ok store
ok cached weights
ok MCP server
```

I added the unknown key to the temporary configuration and ran `mnv doctor`. It exited 1 with empty stderr.

```text
fail configuration
fix: Correct your configuration: unknown key models.embed.typo
```

I also ran `mnv doctor` with the summarize provider pointing to a local port bound without a listener. It exited 1. The test credential appeared in neither output stream.

```text
fail provider summarize
fix: Check the endpoint http://127.0.0.1:51555, model and API key.
```

All 23 tests passed with `uv run --offline pytest -q tests/test_cli_doctor.py`.

## Files audited

- `src/mnv/cli.py` lines 366–367 and 393–395 define help and usage errors.
- `src/mnv/doctor.py` lines 38–51 format the output and calculate the exit code. Lines 115–152 identify the provider and give a repair hint.
- `tests/test_cli_doctor.py` lines 27–63 check output order and exit codes. The provider tests cover failures and offline use.

## December 28 terminal review

The phase 71 review covered the shared dispatcher, Doctor output and the Markdown notice. No browser screen changed. The earlier scores remain 24/24.

| Pillar | Score | Observation |
|---|---|---|
| Copywriting | 4/4 | The notice names the folder and explains how to enable Markdown. |
| Visuals | 4/4 | The provider failure and its endpoint remedy occupy adjacent lines. |
| Color | 4/4 | Status words distinguish the outcomes in plain text. |
| Typography | 4/4 | The terminal font displays the fixed labels even when masking applies. |
| Spacing | 4/4 | Both collision tests preserved the space after the status and the remedy prefix. |
| Experience design | 4/4 | Offline mode skipped providers. The notice appeared once per affected folder. |

I ran the installed launcher with `mnv doctor --offline` in a temporary folder containing a Markdown file and no store. It exited 1 with empty stderr. These lines appeared on stdout.

```text
fail store
info: team: add .md to suffixes to read Markdown files
```

`uv run --offline pytest -q tests/test_cli_doctor.py tests/test_doctor.py` passed all 54 tests. The review covered `src/mnv/cli.py`, `src/mnv/doctor.py` and `src/mnv/output.py`. No issues found.

## December 28 follow-up

The unattended GSD review reused the existing scores. I checked the installed command again against ONB-002 (Doctor), SRC-012 (Markdown notice) and CFG-003 (secret protection). The branch diff contains no changed browser screens.

I indexed one synthetic transcript with `mnv ingest sample.txt --embedder hash`. With an empty model cache, `mnv doctor --offline` exited 0. Both warnings had an adjacent remedy.

```text
ok configuration
warn data folder
fix: Run mnv sync after configuring sources to create .mnv.
ok store
warn cached weights
fix: Run mnv ingest online to cache model2vec.
ok MCP server
```

With the missing folder, both runs exited 1. The remedy ended with `repair caf\xe9.` under ASCII and `repair café.` under UTF-8. All three runs had empty stderr.

`uv run --no-sync pytest -q tests/test_cli_doctor.py` passed all 63 tests.

## December 28 store and browser checks

The unattended review reused the six scores above. The branch comparison showed changes to the terminal and shared launcher. The page templates were unchanged.

I created a synthetic transcript in `data` and used an empty model cache. After `mnv index data`, `mnv doctor --offline` exited 1.

```text
fail store
fix: Check index and rebuild with mnv ingest.
fail MCP server
fix: Check your stores and reinstall MCP with uv sync.
```

After `mnv ingest data --embedder hash`, Doctor exited 0. Both runs showed the cache warning and its remedy.

```text
ok store
warn cached weights
fix: Run mnv ingest online to cache model2vec.
ok MCP server
```

I started `mnv serve` on loopback and searched for “budget” in Playwright. The result linked to the transcript at 00:00:01. The meeting page showed “Ada Check the budget.” A second query showed “No matches found.” A missing meeting returned 404 and “meeting not found.”

Playwright timed out twice waiting for the Search button to stabilize. Direct mouse clicks on the button and result link worked. Enter also worked for both actions.

`.venv/bin/pytest -q tests/test_cli_doctor.py tests/test_cli_serve.py tests/test_web.py` passed all 105 tests.

## December 28 follow-up after diagnostics integration

The unattended phase review reused the existing scores. I checked the terminal with a fresh synthetic transcript and an empty model cache. Doctor help described the offline flag.

After `mnv index data`, offline Doctor exited 1. It reported `fail store` and `fail MCP server`. The store remedy named `mnv ingest`.

After `mnv ingest data --embedder hash`, offline Doctor exited 0.

```text
ok configuration
warn data folder
fix: Run mnv sync after configuring sources to create .mnv.
ok store
warn cached weights
fix: Run mnv ingest online to cache model2vec.
ok MCP server
```

The missing folder remedy showed `café` in UTF-8 and `caf\xe9` in ASCII. Both runs exited 1. An unknown key produced `fail configuration` and a correction naming the key.

The branch changed no web pages. I checked the shared launcher with Chrome and Playwright. I searched for “budget” and opened the “sample” result using Enter. The meeting page showed “00:00:01 Ada Check the budget.” Both pages returned HTTP 200.
