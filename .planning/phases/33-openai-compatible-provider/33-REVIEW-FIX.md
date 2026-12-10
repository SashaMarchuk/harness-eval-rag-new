# Phase 33 review fixes

| Finding | Resolution | Regression evidence |
| --- | --- | --- |
| WR-01 | Fixed in `faef579`. Object-mode requests include the caller's schema in the prompt on fallback and on subsequent calls using the cached mode. | The fake transport recorded the schema on both requests. |
| WR-02 | Fixed in `85fc168`. The embedder omits inputs that become empty after truncation, preserves their zero rows and counts each cut. | For a single truncated query and a mixed batch, the fake received only the probe and the surviving text. |

Both regression tests failed before the fixes and passed afterward. Re-review found no open findings. All 51 focused tests, 965 default tests and four cache-only model tests passed. Ruff and the whitespace check passed.
