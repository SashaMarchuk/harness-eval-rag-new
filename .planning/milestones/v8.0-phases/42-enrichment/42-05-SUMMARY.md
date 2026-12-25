---
phase: 42-enrichment
plan: "05"
status: complete
completed: 2026-12-25
requirements-completed: [ENR-002]
key-files:
  modified: [src/mnv/enrich.py, tests/test_enrich_publication.py, tests/test_enrich_cache.py]
---

# Segment language validation

The small word lists had no entry for either reported title. The shared validator now consults the bundled large lists when the small lists provide no evidence. It caches recent scores to limit retained memory. Words with no lexical evidence still use the existing language detector.

## Execution evidence

Before the fix, the fixture CLI stored both foreign titles and reused each without another call. Three live regression cases and four cache cases failed on the original code. The remaining controls passed. Commit `9eedc89` adds the regression coverage. Commit `518cb12` changes the shared validator.

After the fix, a foreign field followed by a valid correction took three calls through publication. Two invalid replies consumed two calls and preserved the prior notes and cache. Replacing an invalid cached segment took one call when its meeting summary was already cached. A second run took zero calls. The short English title Status took two calls through first publication and zero on replay.

| Offline check | Result |
| --- | --- |
| Focused publication and cache CLI regressions | 14 passed |
| `uv run pytest -q tests/test_enrich*.py` | 102 passed |
| `uv run pytest` | 2239 passed, 5 model tests deselected |
| `uv run ruff check .` | Passed |

## Corrective execution

The detector omitted German from its first ten guesses for three compounds. When the large meeting-language dictionaries have no match, the validator now searches the remaining large dictionaries before falling back to the detector. The lookup stops at the first decisive mismatch. Unseen vocabulary can require a full scan.

All nine added CLI cases failed before the change. Afterward, each of the three titles triggered a correction and publication took three calls. A correction containing `Projektplan` in either field failed after two attempts. Notes and cache stayed unchanged. Recovery took two fresh calls. Repairing a current or legacy cache entry took one segment call. Replay added no calls.

With `UV_OFFLINE=1` and `HF_HUB_OFFLINE=1`, the focused CLI selection passed 27 cases. `uv run pytest -q tests/test_enrich*.py` passed 115 tests. `uv run pytest` passed 2,252 tests with five model tests deselected. `uv run ruff check .` passed.

## Second corrective execution

All ten new CLI cases failed before the fix. The offline dictionary scan now records separate scores for whole words and compounds. Whole words take precedence. For a transcript name, the validator compares the surrounding words in the meeting language and the competing language.

With the English fixture, `Lieferstatus` in either field triggered correction. A valid correction took three calls through publication. An invalid second attempt left both note tables and the cache unchanged. Current and legacy cache repairs each took one segment call. `Vuex update` and `Proxmox update` published in two calls. Replay added no calls.

With `UV_OFFLINE=1` and `HF_HUB_OFFLINE=1`, the focused CLI selection passed 45 cases. `uv run pytest -q tests/test_enrich*.py` passed 133 tests. `uv run pytest` passed 2,270 tests with five model tests deselected. `uv run ruff check .` and `git diff --check` passed.

## Third corrective execution

All six new CLI cases reproduced the quoted phrase failure from CR-07 before the fix. Commit `3c681a8` checks compound roots before treating quoted words as names. Both fields triggered correction for `Projektplan in Papierform`. Publication took three calls. Repairing either cache format took one segment call. Replay added no calls. The two-product titles still published in two calls.

With `UV_OFFLINE=1` and `HF_HUB_OFFLINE=1`, 67 focused cases passed. `uv run pytest -q tests/test_enrich*.py` passed 155 tests. `uv run pytest` passed 2,292 tests with five model tests deselected. `uv run ruff check .` and `git diff --check` passed.
