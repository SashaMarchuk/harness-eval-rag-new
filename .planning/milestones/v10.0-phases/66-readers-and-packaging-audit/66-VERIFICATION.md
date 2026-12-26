---
phase: 66-readers-and-packaging-audit
verified: 2026-12-26T13:33:58Z
status: passed
score: 7/7
behavior_unverified: 0
overrides_applied: 0
"covered_files": [
  ".planning/phases/66-readers-and-packaging-audit/66-01-PLAN.md",
  ".planning/phases/66-readers-and-packaging-audit/66-01-SUMMARY.md",
  ".planning/phases/66-readers-and-packaging-audit/66-02-PLAN.md",
  ".planning/phases/66-readers-and-packaging-audit/66-02-SUMMARY.md",
  "bench/candidates/packaging/current.py",
  "bench/candidates/packaging/pex.py",
  "bench/candidates/packaging/pipx.py",
  "bench/candidates/packaging/uv_tool.py",
  "bench/candidates/readers/captions.py",
  "bench/candidates/readers/current.py",
  "bench/candidates/readers/pysrt.py",
  "bench/candidates/readers/srt.py",
  "bench/candidates/readers/webvtt.py",
  "bench/packaging.py",
  "bench/packaging_report.py",
  "bench/readers.py",
  "bench/readers_report.py",
  "bench/results/packaging/current.json",
  "bench/results/packaging/install-Darwin-current.json",
  "bench/results/packaging/install-Darwin-pex.json",
  "bench/results/packaging/install-Darwin-pipx.json",
  "bench/results/packaging/install-Darwin-uv_tool.json",
  "bench/results/packaging/install-Linux-current.json",
  "bench/results/packaging/install-Linux-pex.json",
  "bench/results/packaging/install-Linux-pipx.json",
  "bench/results/packaging/install-Linux-uv_tool.json",
  "bench/results/packaging/manifest.json",
  "bench/results/packaging/pex.json",
  "bench/results/packaging/pipx.json",
  "bench/results/packaging/uv_tool.json",
  "bench/results/readers/comparison.json",
  "bench/results/readers/current.json",
  "bench/results/readers/manifest.json",
  "bench/results/readers/pysrt.json",
  "bench/results/readers/srt.json",
  "bench/results/readers/timings.json",
  "bench/results/readers/webvtt.json",
  "bench/test_packaging.py",
  "bench/test_readers.py",
  "docs/audit/packaging.md",
  "docs/audit/readers.md",
  "tests/fixtures/exports/expected.json",
  "tests/fixtures/exports/fireflies.srt",
  "tests/fixtures/exports/otter.srt",
  "tests/fixtures/exports/teams.vtt",
  "tests/fixtures/exports/webex.vtt",
  "tests/fixtures/exports/zoom.vtt"
]
"covered_digest": "v4:sha256:152ef240de7ef544c760d2860cfa986b67dbf12acedf61db0d90ab857eb1e048"
---

# Phase 66 verification

Initial verification of ticket 160 against [BEN-004](../../../openspec/changes/audit-open-alternatives/specs/benchmark/spec.md), task group 9. The audit uses synthetic inputs and the hash embedder. I replayed the reader comparison and inspected the saved installation records.

## Observable results

| Check | Verdict | Evidence |
| --- | --- | --- |
| 01.1 | VERIFIED | The five files under `tests/fixtures/exports/` contain two cues each. The independent rows in `expected.json` include format links for Zoom, Teams, Webex, Otter and Fireflies. |
| 01.2 | VERIFIED | `bench/readers.py` compares ordered speaker, start, end and text fields plus row count. The current reader matched 4/5. WebVTT matched 3/3 via webvtt-py. Both pysrt and srt matched 2/2 SRT files. The single mismatch was the Teams start at 0.250 seconds, parsed as zero. |
| 01.3 | VERIFIED | The pinned replay matched every file, mismatch and format share in `comparison.json` byte for byte. The timing file records fixture bytes and parser nanoseconds separately. |
| 02.1 | VERIFIED | Eight installation records each end with `1. probe, Ada, --:--:--`. The macOS and Linux times in seconds were 80.955 and 108.549 for uv sync, 176.313 and 172.247 for uv tool install, 240.570 and 231.520 for pipx, and 122.929 and 144.663 for PEX. |
| 02.2 | VERIFIED | The packaging report explains the missing Windows measurements by runner availability. The readers report identifies unsupported combinations and fallback use. |
| 02.3 | VERIFIED | All eight wheel totals match the sums of individual file sizes. Each record has positive installed bytes and elapsed time. The reports distinguish these quantities and identify excluded downloads. |
| 01.4 and 02.4 | VERIFIED | Both Markdown files match their renderers exactly. The source, version and license tables cover four candidates per area. The eight retrieval records contain 240 matching question IDs each. I recomputed the four metrics overall and for each of five tags from individual scores. All aggregates matched within 1e-9. Each record contains six cost values. |

## Artifacts and links

The GSD artifact checks passed all six individual files. The two result paths are directories. I checked their contents with `git ls-tree -r --name-only HEAD bench/results/readers bench/results/packaging` and confirmed seven reader files and thirteen packaging files. Both report links passed the GSD link check. The other four links use indirect calls.

| Path | Verified connection |
| --- | --- |
| `bench/readers.py` | Imports each parser by name. The current adapter aliases `mnv.ingest.parse_transcript_bytes` at `bench/candidates/readers/current.py`. The alternative adapters convert captions to utterances and fall back to the current parser for unsupported inputs. |
| `bench/packaging.py` | Creates fresh directories and a synthetic probe. The installed executable resolves through `pyproject.toml` to `mnv.cli:main`. The index and search handlers in `src/mnv/cli.py` produce the ranked hit. |
| `bench/run.py` | Resolves both current adapters dynamically. They use the shared retrieval adapter in `bench/candidates/embeddings/current.py`. The runner calls its build and query methods and records the scores and costs. |
| `docs/audit/readers.md` and `docs/audit/packaging.md` | The two report scripts read JSON measurements, render the tables and include the recorded commands. The saved-results tests compare the full rendered documents with the tracked files. |

## Checks

- `UV_OFFLINE=1 uv run --with webvtt-py==0.5.1 --with pysrt==1.1.2 --with srt==3.5.3 python bench/readers.py --check` exited 0.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest bench` passed 34 tests. This includes the report checks, field mismatch cases, parser restoration after a failed build and the ranked-hit timing boundary.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest` passed 2,673 tests in 355.73 seconds. The configured default excluded five model tests. Together with the bench suite, 2,707 tests passed.
- `UV_OFFLINE=1 uv run ruff check .` passed.
- `openspec validate --all --strict` passed all 23 items.
- `git diff --check 64a2b930 HEAD` passed. The diff against the classification revision for `src/mnv pyproject.toml uv.lock` was empty.

No unresolved debt markers or stub implementations appeared in the audit code. Neither plan declared a separate shell probe or deferred human check. The plans both map to BEN-004. No other requirement maps to this phase.
