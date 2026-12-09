---
phase: 21-embeddings
plan: "03"
status: complete
requirements: [EMB-002]
---

## Implementation evidence

The marked ranking test passes `local_files_only=True` through the production factory to the pinned snapshot lookup. Ordinary runtime calls default to `False`. The README includes a separate cache-population command. The proposal quotation matched the AGENTS.md bullet verbatim.

The extended loader spy initially reported three failures, including rejection of the new keyword. After implementation it observed the expected cache policy for explicit and default production selection and for the cache-only call. All three used the same revision, file allowlist and local model loader.

| Run | Observed result |
| --- | --- |
| Empty cache, `HF_HUB_OFFLINE=1 uv run pytest -q` | 452 passed, 1 deselected. Zero files in the temporary HF cache afterward. |
| Empty cache, `HF_HUB_OFFLINE=0 uv run --no-sync pytest -q -m model` | Expected exit 1, 1 failed and 452 deselected. The Hub raised LocalEntryNotFoundError identifying local-files-only resolution. ModelLoadError named minishlab/potion-base-8M. Zero files in the temporary HF cache afterward. |
| Populated cache, same explicit command and environment flag | 1 passed, 452 deselected. The real encoder produced three 256-dimensional float32 unit vectors and the billing pair ranked above the hiring pair. |
| `uv run --offline --no-sync ruff check .` | Passed. |

All three pytest processes ran with `UV_OFFLINE=1` under macOS sandbox-exec with the profile `(version 1) (allow default) (deny network*)`. Each empty-cache run used a fresh HF_HOME with both HF_HUB_CACHE and HUGGINGFACE_HUB_CACHE pointing to its hub subdirectory.
