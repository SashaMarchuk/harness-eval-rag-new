"""Compare local translation candidates on aligned public data and synthetic cases."""

import json
import math
import re
from collections import Counter

from translation_data import LANGUAGES, validate_rows


def load_model(path, routes):
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    torch.set_num_threads(4)
    options = {"local_files_only": True, "trust_remote_code": False}
    tokenizer = MarianTokenizer.from_pretrained(path, **options)
    model = MarianMTModel.from_pretrained(path, **options).cpu().eval()

    @torch.inference_mode()
    def translate(lang, texts):
        output = []
        for start in range(0, len(texts), 16):
            batch = [routes[lang] + text for text in texts[start : start + 16]]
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
