"""Measure ingest decisions and translation throughput with cached inputs only.

HF_HUB_OFFLINE=1 uv run --offline --extra translate --with pyarrow==22.0.0 \
    python bench/language_detection.py
"""

import json
import os
import random
import sys
from itertools import cycle, islice
from pathlib import Path
from time import perf_counter

import translation_data as data
from translation import count_kept

if __name__ == "__main__":
    # Avoid shadowing the installed packaging library with bench/packaging.py.
    sys.path.pop(0)

from mnv import local_translation, translation

CASES = {
    **{lang: (lang,) for lang in data.COLUMNS},
    "es/en 1:1": ("es", "en"),
    "es/en 1:4": ("es", "en", "en", "en", "en"),
    "de/fr/en 1:1:1": ("de", "fr", "en"),
}
AUDIT = data.ROOT / "docs/audit/translation.md"
SECTION = "## Meeting language detection"


def cut(sentences, rng):
    for sentence in sentences[:500]:
        words = sentence.split()
        start = 0
        while len(words) - start >= 3:
            end = start + rng.randint(3, 12)
            yield " ".join(words[start:end])
            start = end


def meetings(pieces, pattern, size):
    streams = {lang: iter(pieces[lang]) for lang in pattern}
    schedule = cycle(pattern)
    while True:
        group = []
        for lang in islice(schedule, size):
            text = next(streams[lang], None)
            if text is None:
                return
            group.append((lang, text))
        yield group


def measure(groups):
    missed = non_english = sent = english = 0
    for group in groups:
        detected = translation.meeting_languages([text for _, text in group])
        for (actual, text), language in zip(group, detected, strict=True):
            translate = language in local_translation.SUPPORTED and translation.eligible(text)
            if actual == "en":
                english += 1
                sent += translate
            else:
                non_english += 1
                missed += not translate
    if not english + non_english:
        raise ValueError("no complete meetings")
    return missed, non_english, sent, english


def rate(errors, total):
    return f"{errors}/{total} ({errors / total:.2%})" if total else "N/A"


def detection_table(rows):
    rng = random.Random(7)
    pieces = {lang: list(cut(rows[lang], rng)) for lang in data.COLUMNS}
    lines = [
        SECTION,
        "",
        ("We split the first 500 devtest sentences per language into 3–12 word pieces "
        "with seed 7. We discarded tails under three words and incomplete meetings. "
        "Each mix cycles continuously across meeting boundaries."),
        "",
        ("A miss includes every non-English piece that would skip translation, including "
        "unsupported classifications. The English rate counts pieces sent for translation. "
        "The limits apply only to 40-piece meetings."),
        "",
        "| Pieces per meeting | Case | Non-English missed (≤3%) | English sent (≤2%) |",
        "| ---: | --- | ---: | ---: |",
    ]
    failures = []
    for size in (40, 12):
        for name, pattern in CASES.items():
            missed, non_english, sent, english = measure(meetings(pieces, pattern, size))
            lines.append(
                f"| {size} | {name} | {rate(missed, non_english)} | {rate(sent, english)} |"
            )
            if size == 40 and (100 * missed > 3 * non_english or 100 * sent > 2 * english):
                failures.append(name)
    lines.extend([
        "",
        ("In short meetings, a minority language can fall below 10% of the vote weight. "
        "The lead's trial missed 11.3% of Spanish pieces in the 12-piece es/en 1:4 case."),
    ])
    return "\n".join(lines), failures


def timing(model):
    # 200 distinct ten-word sentences. Compare replies in source order.
    texts = [f"La caja número {i} está vacía en la tienda central." for i in range(101, 301)]
    assert sum(len(text.split()) for text in texts) == 2000
    ordered = sorted(enumerate(texts), key=lambda pair: len(pair[1]))
    model.batch([texts[0]])
    start = perf_counter()
    single = [model(text) for text in texts]
    elapsed = perf_counter() - start
    start = perf_counter()
    batched = [None] * len(texts)
    for offset in range(0, len(ordered), 32):
        batch = ordered[offset:offset + 32]
        replies = model.batch([text for _, text in batch])
        for (index, _), reply in zip(batch, replies, strict=True):
            batched[index] = reply
    duration = perf_counter() - start
    if not all(batched):
        raise ValueError("incomplete batched output")
    differences = sum(a != b for a, b in zip(single, batched, strict=True))
    return elapsed, duration, differences


def model_report():
    import torch

    torch.set_num_threads(4)
    model = local_translation.load_model()
    tokens = ("3.14", "2.5.1", "v1.2.3", "4.18.2", "config.yaml", "example.org")
    results = []
    failures = []
    for token in tokens:
        text = f"El código de la versión es {token}."
        kept = count_kept(model(text), [token]) == 1
        results.append(f"`{token}` {'kept' if kept else 'lost'}")
        if not kept:
            failures.append(token)
    elapsed, duration, differences = timing(model)
    ratio = elapsed / duration
    if ratio < 4:
        failures.append("speedup below 4×")
    if differences:
        failures.append("output differences need padding verification")
    report = (
        "## Cached local model\n\n"
        "We tested each token in a separate Spanish sentence. "
        + ", ".join(results)
        + ".\n\n"
        "We used four CPU threads, one warmup and no translation cache. "
        "Both runs translated the same synthetic meeting of 200 ten-word sentences. "
        f"Single sentences took {elapsed:.3f} s. Batches of 32 took {duration:.3f} s "
        f"({ratio:.2f}× faster). {differences} of 200 replies differed after restoring order. "
        "The reference scores above use batches of 32 on the full devtest set."
    )
    return report, failures


def main():
    os.environ["HF_HUB_OFFLINE"] = "1"
    manifest = json.loads(data.MANIFEST.read_text())
    data.validate_manifest(manifest)
    cache = Path(os.environ.get("TRANSLATION_CACHE", "~/.cache/mnv/translation")).expanduser()
    name = "devtest.parquet"
    path = data.safe_path(cache / "flores", name)
    data.verify_file(path, manifest["dataset"]["files"][name])
    table, failures = detection_table(data.read_flores(path))
    prefix = AUDIT.read_text().partition(SECTION)[0].rstrip()
    AUDIT.write_text(f"{prefix}\n\n{table}\n")
    print(table, flush=True)
    report, model_failures = model_report()
    AUDIT.write_text(f"{prefix}\n\n{table}\n\n{report}\n")
    print(report)
    if failures or model_failures:
        raise SystemExit("Failed checks: " + ", ".join(failures + model_failures))


if __name__ == "__main__":
    main()
