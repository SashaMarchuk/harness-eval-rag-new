---
phase: 80-translator-choice
verified: 2026-12-28T02:30:37Z
status: passed
score: 7/7 must-haves verified
covered_files: [
    ".planning/phases/80-translator-choice/80-01-PLAN.md",
    ".planning/phases/80-translator-choice/80-01-SUMMARY.md",
    ".planning/phases/80-translator-choice/80-02-PLAN.md",
    ".planning/phases/80-translator-choice/80-02-SUMMARY.md",
    "README.md",
    "bench/results/translation/big.json",
    "bench/results/translation/ine.json",
    "bench/results/translation/mul.json",
    "bench/translation.py",
    "bench/translation_data.py",
    "bench/translation_inputs.json",
    "docs/audit/translation.md",
    "src/mnv/local_translation.py",
    "tests/eval/translation/cases.json",
    "tests/test_translation_bench.py",
    "tests/test_translation_choice.py"
  ]
covered_digest: "v4:sha256:c87e507da2b11afe9740396963b4c70eab07d8cde8e353419eeab51f2ec58ba5"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 80 — Translator choice

Initial verification of ticket 205 (local translator selection). The roadmap lists TRN-002 (local translator choice) and no separate success criteria. Both plans cover this requirement. No orphaned requirements or human checks appeared.

## Observable truths

| Plan | Check | Status | Evidence |
| --- | --- | --- | --- |
| 80-01 | D3 benchmark | Verified | The default roster in `bench/translation.py` dispatches three workers via `uv run --locked --with`. Each loads the same pinned devtest file and uses CPU inference. All three pinned model cards returned `license: apache-2.0`. |
| 80-01 | D3 metrics | Verified | Each tracked JSON has es, fr, de and uk chrF scores, 92,640 source words, protected counts, elapsed seconds, derived speed and download bytes. `records()` checks the inputs, model metadata, sizes and speed arithmetic. |
| 80-01 | Offline replay | Verified | `test_replay_run` used fixed outputs and a fake clock. The fixture rejects sockets, URL downloads and live model loading. |
| 80-02 | D3 selection | Verified | Independent calculation gave mul 54.4913 (24/27), ine 57.6611 (25/27) and big 63.5265 (26/27). Only big qualified. `test_selection_boundaries` exercised the exact threshold, smaller download tie-break and unrounded ranking. |
| 80-02 | TRN-002 scenario 1 | Verified | `test_choice_follows_results` read all committed JSON files, selected the winner and checked every audit row. The audit, local pin and README table agree on `Helsinki-NLP/opus-mt-tc-bible-big-ine-deu_eng_fra_por_spa` at revision `6b03579ab477751c0642fa61cdc57a56bdfce2a1`. |
| 80-02 | TRN-002 scenario 2 | Verified | `test_protected_tokens` checked the cases digest, denominator and integer ratio. The winner kept 26 of 27 tokens (96.30%). |
| 80-02 | Repeat | Verified | The verification worker ran `TRANSLATION_CACHE=.verify-cache HF_HUB_OFFLINE=1 uv run --locked python bench/translation.py --candidate big --output-dir .verify-cache/repeat`. Python comparison found identical stable fields, including 92,640 words and 26/27 tokens. Only elapsed time and derived speed varied. The repeat took 273.172395 seconds at 2.948752 seconds per 1,000 words. The original took 208.540215 seconds at 2.251082 seconds per 1,000 words. |

## Artifacts and key links

The GSD file checker passed six files. It treats the results directory as a file. `git ls-files` confirmed three tracked JSON files there. The link checker matched the manifest and audit paths. Manual inspection and passing tests confirmed the other three links through Python imports and a directory glob.

| Source | Target | Evidence |
| --- | --- | --- |
| `bench/translation.py` | `bench/translation_data.py` | `measure` calls imported `load_inputs` before inference. |
| `bench/translation_data.py` | `bench/translation_inputs.json` | `validate_files` binds URLs to repositories and revisions. `fetch_files` checks SHA-256 and length on both cache hits and downloads. `read_flores` checks 1,012 aligned sentences per language. |
| `bench/translation_data.py` | `tests/eval/translation/cases.json` | `load_inputs` reads 12 synthetic cases and hashes their bytes. `run_candidate` counts exact protected occurrences. |
| `tests/test_translation_choice.py` | `bench/results/translation/` | `records()` reads the JSON glob and checks the roster and input hashes. |
| `tests/test_translation_choice.py` | `src/mnv/local_translation.py` | The test imports both constants and compares them to the computed winner. |
| `tests/test_translation_choice.py` | `docs/audit/translation.md` and `README.md` | The test checks the published choice, metrics and 924,864,322-byte download. Configuration links to the dedicated local translator table. |

## Checks

- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --locked pytest -q` — 3,774 passed, five deselected by the default model filter and one expected failure in 457.84 seconds.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --locked ruff check .` — all checks passed.
- `openspec validate --all --strict` — 26 passed, zero failed.
- Four targeted pytest cases passed in 0.02 seconds. These were the two scenario tests, `test_selection_boundaries` and `test_replay_run`.
- `git diff --stat b62f472 HEAD -- pyproject.toml uv.lock` showed no changes from the classification baseline.
- `git ls-files` listed no Parquet files or model weights. The downloader requests public artifacts only. The translator reads public rows and synthetic cases locally.
- The phase files contained no unresolved debt markers or empty implementations. No shell probes were declared. The benchmark writes measured output directly to JSON. This phase has no dynamic page.

## Coverage

TRN-002 (local translator choice) is verified by plans 80-01 and 80-02. The translation role belongs to a later phase. No gaps or human checks remain for this phase.

_Verifier: gsd-verifier_
