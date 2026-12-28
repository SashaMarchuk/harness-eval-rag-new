---
phase: 80-translator-choice
verified: 2026-12-28T03:18:46Z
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
    "tests/test_config_docs.py",
    "tests/test_translation_bench.py",
    "tests/test_translation_choice.py"
  ]
covered_digest: "v4:sha256:a7226dff9981e059f50f674bb87e6a4bb996fbce2ffab070ba431a01005580c3"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 7/7
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 80 — Translator choice

Re-verification of ticket 205 (local translator selection). The roadmap lists TRN-002 (local translator choice) and no separate success criteria. Both plans cover this requirement. No orphaned requirements or human checks appeared.

## Observable truths

| Plan | Check | Status | Evidence |
| --- | --- | --- | --- |
| 80-01 | D3 benchmark | Verified | The default roster in `bench/translation.py` dispatches three workers via `uv run --locked --with`. Each loads the same pinned devtest file and uses CPU inference. The three pinned model cards fetched from the audit URLs returned `license: apache-2.0`. |
| 80-01 | D3 metrics | Verified | Each tracked JSON has es, fr, de and uk chrF scores, 92,640 source words, protected counts, elapsed seconds, derived speed and download bytes. `records()` checks the inputs, model metadata, sizes and speed arithmetic. |
| 80-01 | Offline replay | Verified | `test_replay_run` used fixed outputs and a fake clock. The fixture rejects sockets, URL downloads and live model loading. |
| 80-02 | D3 selection | Verified | Independent calculation gave mul 54.4913 (24/27), ine 57.6611 (25/27) and big 63.5265 (26/27). Only big qualified. `test_selection_boundaries` exercised the exact threshold, smaller download tie-break and unrounded ranking. |
| 80-02 | TRN-002 scenario 1 | Verified | `test_choice_follows_results` read all committed JSON files, selected the winner and checked every audit row. The audit, local pin and README configuration row agree on `Helsinki-NLP/opus-mt-tc-bible-big-ine-deu_eng_fra_por_spa` at revision `6b03579ab477751c0642fa61cdc57a56bdfce2a1`. |
| 80-02 | TRN-002 scenario 2 | Verified | `test_protected_tokens` checked the cases digest, denominator and integer ratio. The winner kept 26 of 27 tokens (96.30%). |
| 80-02 | Repeat | Verified | The verification worker ran `TRANSLATION_CACHE=.verify-cache UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --locked python bench/translation.py --candidate big --output-dir .verify-cache/repeat`. Python equality after removing `elapsed_seconds` and `seconds_per_1000_words` confirmed identical stable fields, including 92,640 words and 26/27 tokens. Only elapsed time and derived speed varied. Recomputing speed from elapsed time and word count matched exactly. The repeat took 291.220551 seconds at 3.143572 seconds per 1,000 words. The original took 208.540215 seconds at 2.251082 seconds per 1,000 words. |

## Artifacts and key links

The GSD file checker passed six files across both plans. It treats the results directory as a file. `git ls-files` confirmed three tracked JSON files there. The link checker matched the manifest and audit paths. Manual inspection and passing tests confirmed the other three links through Python imports and a directory glob.

| Source | Target | Evidence |
| --- | --- | --- |
| `bench/translation.py` | `bench/translation_data.py` | `measure` calls imported `load_inputs` before inference. |
| `bench/translation_data.py` | `bench/translation_inputs.json` | `validate_files` binds URLs to repositories and revisions. `fetch_files` checks SHA-256 and length on both cache hits and downloads. `read_flores` checks 1,012 aligned sentences per language. |
| `bench/translation_data.py` | `tests/eval/translation/cases.json` | `load_inputs` reads 12 synthetic cases and hashes their bytes. `run_candidate` counts exact protected occurrences. |
| `tests/test_translation_choice.py` | `bench/results/translation/` | `records()` reads the JSON glob and checks the roster and input hashes. |
| `tests/test_translation_choice.py` | `src/mnv/local_translation.py` | The test imports both constants and compares them to the computed winner. |
| `tests/test_translation_choice.py` | `docs/audit/translation.md` and `README.md` | The test checks the published choice, metrics and 924,864,322-byte download. The `models.translate` row marks the role as planned. The loader table test passed separately. |

## Checks

- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --locked pytest -q` — 3,776 passed, five deselected by the default model filter and one expected failure in 518.63 seconds.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --locked ruff check .` — all checks passed.
- `openspec validate --all --strict` — 26 passed, zero failed.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --locked pytest -q` with four named tests passed in 2.28 seconds. These were the two scenario tests, `test_selection_boundaries` and `test_replay_run`. `tests/test_config_docs.py::test_readme_configuration_table_matches_loader` passed separately in 0.44 seconds.
- `git diff --stat b62f472 HEAD -- pyproject.toml uv.lock` showed no changes from the classification baseline.
- `git ls-files` listed no Parquet files or model weights. The benchmark downloader requests public artifacts only. The repeat used a fresh worktree cache. It fetched public files directly under the manifest URLs. The translator reads public rows and synthetic cases locally.
- The changed implementation, documentation and tests contained no unresolved debt markers or empty implementations. No shell probes were declared. The benchmark writes measured output directly to JSON. This phase has no dynamic page.

## Coverage

TRN-002 (local translator choice) is verified by plans 80-01 and 80-02. The translation role belongs to a later phase. The phase has no context decisions or deferred manual checks. No gaps, advisory findings or human checks remain for this phase.

_Verifier: gsd-verifier_
