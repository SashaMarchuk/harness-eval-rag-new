# Ticket 62 reconciliation evidence for draft PR 65

Run this block from the reconciled repository root with the pinned model already in the Hugging Face cache. Each installed eval invocation captures stdout, stderr and process status separately.

```sh
set -eu
uv sync --locked --offline
export HF_HUB_OFFLINE=1
unset HF_HUB_DISABLE_PROGRESS_BARS
mnv="$PWD/.venv/bin/mnv"
scratch=$(mktemp -d "$PWD/.verify62.XXXXXX")
trap 'rm -r -- "$scratch"' EXIT
for backend in model2vec hash; do
    "$mnv" ingest data --embedder "$backend" --store "$scratch/$backend"
    rc=0
    "$mnv" eval --store "$scratch/$backend" >"$scratch/out" 2>"$scratch/err" || rc=$?
    cat "$scratch/out"
    printf 'exit=%d stderr_bytes=%d\n' "$rc" "$(wc -c < "$scratch/err")"
    test "$rc" -eq 0
    test ! -s "$scratch/err"
    case "$backend" in
        model2vec) set -- 0.95 1.00 0.80 ;;
        hash) set -- 0.80 0.90 0.75 ;;
    esac
    printf 'utterance_hit@5: %s\nsegment_hit@3: %s\nmeeting_hit@1: %s\n' "$@" | cmp - "$scratch/out"
done
rc=0
HF_HOME="$scratch/empty" HF_HUB_CACHE="$scratch/empty" HUGGINGFACE_HUB_CACHE="$scratch/empty" \
    "$mnv" eval --store "$scratch/model2vec" >"$scratch/out" 2>"$scratch/err" || rc=$?
cat "$scratch/err"
printf 'exit=%d stdout_bytes=%d\n' "$rc" "$(wc -c < "$scratch/out")"
test "$rc" -eq 1
test ! -s "$scratch/out"
printf '%s\n' 'mnv: error: Could not load minishlab/potion-base-8M' | cmp - "$scratch/err"
```

## Results

| Check | Observed result |
| --- | --- |
| Locked offline sync and Ruff | Passed |
| Full default suite under the full-test-suite slot | 726 passed, 4 deselected |
| Offline opt-in model suite | 4 passed, 726 deselected |
| Focused eval, MCP query, semantic CLI and installed stdio search tests | 47 passed, 2 deselected |
| Installed eval on model2vec | 0.95 / 1.00 / 0.80, exit 0, 62 stdout bytes, 0 stderr bytes |
| Installed eval on hash | 0.80 / 0.90 / 0.75, exit 0, 62 stdout bytes, 0 stderr bytes |
| Empty-cache model load | Exit 1, empty stdout, exact error line matched |
| Staged whitespace and protected-path comparison against b002ffb | Passed |

Both the pinned-model threshold test and the default-path installed eval test ran with the real cached model. Reproduce the test suites with `HF_HUB_OFFLINE=1 uv run --offline pytest` and `HF_HUB_OFFLINE=1 uv run --offline pytest -m model`. The worker acquired the harness heavy slot with a 120-second wait for the full default run and released it on completion.
