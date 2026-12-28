---
phase: 70-demo
verified: 2026-12-27T03:31:03Z
status: passed
score: 5/5 must-haves verified
covered_files: [".planning/phases/70-demo/70-01-PLAN.md",".planning/phases/70-demo/70-01-SUMMARY.md","README.md","src/mnv/cli.py","src/mnv/demo.py","src/mnv/demo_data/Design review.txt","src/mnv/demo_data/Launch review.txt","src/mnv/demo_data/README.md","src/mnv/demo_data/Support sync.vtt","tests/test_cli_errors.py","tests/test_demo.py"]
covered_digest: "v4:sha256:d2a51292a29e26340f3452896410a8b50c57e047ad3cd06d3ed7991d6563be00"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 70 Demo verification

Initial verification of ticket 165 against [ONB-001](../../../openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md), the roadmap and 70-01-PLAN.md. The prerequisite commit recorded for ticket 184 passed the ancestry check with `git merge-base --is-ancestor afc2f4e HEAD`.

## Observable truths

| Check | Verdict | Evidence |
| --- | --- | --- |
| ONB-001 fresh machine | VERIFIED | 0.60 seconds. One notice read “Model unavailable. Using keyword search only.” The directory was empty afterward. `test_fresh_machine` forbids configuration and socket access. `test_cleanup_on_failure` checks cleanup after a search error. |
| ONB-001 cached weights | VERIFIED | 0.62 seconds using the pinned potion-base-8M snapshot. No notice. Python profiling of the installed entry point recorded `_hybrid_hits`, `bm25_scores`, `embed_query`, `hits_for_store` and `merge_hits`. `test_hybrid` checked both score contributions and cleanup. |
| ONB-001 synthetic data | VERIFIED | `test_package` parsed Launch review and Design review as TXT and Support sync as WebVTT. The offline wheel matched all three files and the adjacent README byte for byte. The README identifies the speakers and events as fictional. |
| Design D1 | VERIFIED | The two `test_hybrid` cases recorded local-only loading by default and permission only with `--download`. `test_demo_usage_error` rejected `--d`, an unknown option and an extra argument before dispatch. |
| Project documentation | VERIFIED | README.md line 9 covers both search paths, the temporary index and explicit download option. |

## Runtime evidence

I ran the installed `mnv demo` twice via `sandbox-exec -p '(version 1)(allow default)(deny network*)'` with `HF_HUB_OFFLINE=1`. Each run used a new empty directory for the working directory, home and temporary files. The first used an empty cache path. The second used the existing Hugging Face cache. Both exited 0 with empty stderr and no residual files.

Both printed “When is the launch date?” followed by `Launch review | Maya | 01:15`, `Design review | Lin | 02:05` and `Support sync | Omar | 00:32`. The first excerpt gave June 18. The final lines were `mnv index data`, `mnv search "billing"` and `mnv serve`.

## Artifacts and wiring

GSD found all four planned artifacts. Its link matcher missed three Python imports because the plan uses prose descriptions. Direct inspection and runtime checks verified each link.

- `src/mnv/cli.py:369–372,415–421` registers the exact flag and returns from `run_demo` before configuration loading.
- `src/mnv/demo.py` copies package resources into a temporary directory. The loader passes `local_files_only=not download` through `src/mnv/embeddings.py:64–71,114` to the snapshot loader. The loaded model is reused for the query.
- The fallback indexes the files and reads titles from the index. The hybrid path inserts parsed transcripts into DuckDB and supplies keyword and vector scores to `src/mnv/find.py:216,248`. Both paths format actual hit fields.
- The implementation diff from the planning commit covers the command, bundled data, tests and README. The shared parser and error cases were appended. No debt markers, missing probes, deferred checks or human checks surfaced.

## Automated checks

- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --no-sync pytest -q tests/test_demo.py tests/test_cli_errors.py` passed all eight cases.
- `uv run --no-sync ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 25 items.

- `uv run --offline pytest -q` exited 0 with 2691 passed, 5 deselected and 1 expected failure in 336.97 seconds.
