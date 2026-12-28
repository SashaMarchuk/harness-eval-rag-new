"""Compare local translation candidates on aligned public data and synthetic cases."""

import argparse
import json
import math
import os
import platform
import re
import subprocess
import sys
import tempfile
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from translation_data import (
    LANGUAGES,
    MANIFEST,
    ROOT,
    load_inputs,
    validate_manifest,
    validate_rows,
)

PACKAGES = (
    "transformers==4.57.3",
    "torch==2.9.1",
    "sentencepiece==0.2.1",
    "sacrebleu==2.5.1",
    "pyarrow==22.0.0",
)
BATCH_SIZE = 32
THREADS = 4


def load_model(path, routes):
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    torch.set_num_threads(THREADS)
    options = {"local_files_only": True, "trust_remote_code": False}
    tokenizer = MarianTokenizer.from_pretrained(path, **options)
    model = MarianMTModel.from_pretrained(path, **options).cpu().eval()

    @torch.inference_mode()
    def translate(lang, texts):
        output = []
        for start in range(0, len(texts), BATCH_SIZE):
            batch = [routes[lang] + text for text in texts[start : start + BATCH_SIZE]]
            inputs = tokenizer(batch, padding=True, return_tensors="pt")
            generated = model.generate(**inputs, num_beams=1, do_sample=False, max_new_tokens=256)
            output.extend(tokenizer.batch_decode(generated, skip_special_tokens=True))
        return output

    return translate


def count_kept(text, protected):
    kept = 0
    for token, expected in Counter(protected).items():
        if not token or not token.strip():
            raise ValueError("empty protected token")
        pattern = rf"(?<!\w){re.escape(token)}(?!\w)"
        kept += min(expected, len(re.findall(pattern, text)))
    return kept


def checked_output(translate, lang, texts):
    output = translate(lang, texts)
    if len(output) != len(texts) or any(not line.strip() for line in output):
        raise ValueError(f"incomplete output for {lang}")
    return output


def run_candidate(
    candidate, rows, cases, hashes, translate, score, clock, output_dir, *, metric, runtime
):
    validate_rows(rows)
    words = sum(len(line.split()) for lang in LANGUAGES for line in rows[lang])
    total = sum(len(case["protected"]) for case in cases)
    if not total:
        raise ValueError("no protected tokens")
    for case in cases:
        if case["language"] not in LANGUAGES or count_kept(case["text"], case["protected"]) != len(
            case["protected"]
        ):
            raise ValueError("invalid protected spans")
    kept = 0
    for case in cases:
        output = checked_output(translate, case["language"], [case["text"]])
        kept += count_kept(output[0], case["protected"])

    start = clock()
    translations = {lang: checked_output(translate, lang, rows[lang]) for lang in LANGUAGES}
    elapsed = clock() - start
    if not math.isfinite(elapsed) or elapsed <= 0:
        raise ValueError("invalid elapsed time")
    scores = {lang: score(translations[lang], rows["en"]) for lang in LANGUAGES}
    if not all(0 <= value <= 100 for value in scores.values()):
        raise ValueError("invalid chrF")
    result = {
        **{key: candidate[key] for key in ("id", "model", "revision", "license")},
        "inputs": hashes,
        "scores": scores,
        "kept": kept,
        "total": total,
        "elapsed_seconds": elapsed,
        "words": words,
        "seconds_per_1000_words": elapsed * 1000 / words,
        "download_bytes": sum(file["bytes"] for file in candidate["files"].values()),
        "metric": metric,
        "runtime": runtime,
        "command": f"uv run python bench/translation.py --candidate {candidate['id']}",
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / f"{candidate['id']}.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return result


def worker_command(candidate_id, staging):
    command = ["uv", "run", "--locked"]
    for package in PACKAGES:
        command.extend(["--with", package])
    return command + [
        "python",
        "bench/translation.py",
        "--worker",
        candidate_id,
        "--output-dir",
        str(staging.absolute()),
    ]


def dispatch(candidates, output_dir, worker):
    expected = {candidate["id"] + ".json" for candidate in candidates}
    if output_dir.is_symlink():
        raise ValueError("invalid output directory")
    if output_dir.exists():
        for path in output_dir.iterdir():
            if path.name not in expected:
                raise ValueError("stale files in output directory")
            if path.is_symlink() or not path.is_file():
                raise ValueError("invalid result file in output directory")
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_dir.parent) as temporary:
        staging = Path(temporary)
        for candidate in candidates:
            worker(worker_command(candidate["id"], staging))
        if {path.name for path in staging.iterdir()} != expected:
            raise ValueError("incomplete worker results")
        for candidate in candidates:
            path = staging / (candidate["id"] + ".json")
            result = json.loads(path.read_text())
            for field in ("id", "model", "license", "revision"):
                if field in candidate and result[field] != candidate[field]:
                    raise ValueError("worker identity mismatch")
            if set(result["scores"]) != set(LANGUAGES) or not all(
                0 <= value <= 100 for value in result["scores"].values()
            ):
                raise ValueError("invalid worker scores")
            if not 0 <= result["kept"] <= result["total"] or not result["total"]:
                raise ValueError("invalid protected counts")
        output_dir.mkdir(exist_ok=True)
        for name in sorted(expected):
            (staging / name).replace(output_dir / name)


def measure(manifest, candidate, output_dir):
    from sacrebleu.metrics import CHRF

    cache = Path(os.environ.get("TRANSLATION_CACHE", "~/.cache/mnv/translation")).expanduser()
    model, rows, cases, hashes = load_inputs(cache, manifest, candidate)
    translate = load_model(model, candidate["routes"])
    for lang in LANGUAGES:
        checked_output(translate, lang, rows[lang][:BATCH_SIZE])
    metric = CHRF()
    metric.corpus_score(["warmup"], [["warmup"]])
    runtime = {
        "device": "cpu",
        "system": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "threads": THREADS,
        "batch_size": BATCH_SIZE,
        "num_beams": 1,
        "do_sample": False,
        "max_new_tokens": 256,
        "warmup_per_language": BATCH_SIZE,
        "packages": {name: version(name) for name in (p.split("==")[0] for p in PACKAGES)},
    }
    run_candidate(
        candidate,
        rows,
        cases,
        hashes,
        translate,
        lambda hypotheses, references: metric.corpus_score(hypotheses, [references]).score,
        perf_counter,
        output_dir,
        metric=str(metric.get_signature()),
        runtime=runtime,
    )


def main():
    manifest = json.loads(MANIFEST.read_text())
    validate_manifest(manifest)
    candidates = {entry["id"]: entry for entry in manifest["candidates"]}
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--candidate", choices=candidates)
    selection.add_argument("--worker", choices=candidates, help=argparse.SUPPRESS)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    if args.worker:
        # bench/packaging.py shadows the installed packaging library in script mode.
        if sys.path[0] == str(ROOT / "bench"):
            sys.path.pop(0)
        measure(manifest, candidates[args.worker], args.output_dir)
        return
    if args.candidate and not args.output_dir:
        parser.error("--candidate requires --output-dir for an isolated repeat")
    output = args.output_dir or ROOT / "bench/results/translation"
    roster = [candidates[args.candidate]] if args.candidate else list(candidates.values())
    dispatch(roster, output, lambda command: subprocess.run(command, cwd=ROOT, check=True))


if __name__ == "__main__":
    main()
