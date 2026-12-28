"""Measure paired retrieval on synthetic meetings, or check the offline floors."""
import argparse
import hashlib
import json
import os
import platform
import sys
import tempfile
from collections import defaultdict
from datetime import date
from decimal import Decimal
from importlib.metadata import version
from pathlib import Path
from statistics import mean
from types import SimpleNamespace
from unittest.mock import patch

from mnv import embeddings, local_translation, retrieval_eval, role_chat, translation
from mnv.config import Config, RoleConfig
from mnv.find import Filters
from mnv.store import ingest

if __package__:
    from .compare import bootstrap, number, questions
else:
    from compare import bootstrap, number, questions

    # bench/packaging.py shadows the packaging dependency of transformers.
    if Path(sys.path[0]).resolve() == Path(__file__).resolve().parent:
        sys.path.pop(0)

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "tests/eval/bench"
REPLIES = ROOT / "bench/results/language-modes"
AUDIT = ROOT / "docs/audit/language-modes"
MODES = ("multilingual", "english")
OFFLINE = "UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1"
COMMANDS = {
    "model2vec": f"{OFFLINE} uv run --extra translate python bench/language_modes.py record",
    "hash": f"{OFFLINE} uv run python bench/language_modes.py replay",
}


def evaluate(corpus, gold, directory, embedder, mode, recording):
    config = Config(
        {"embed": RoleConfig(embedder), "translate": RoleConfig("local")},
        frozenset(), frozenset(), language_mode=mode, mode_explicit=True,
    )
    args = SimpleNamespace(store=directory / mode, collection=None, dry_run=False,
                           stage="retrieval", k=[5])
    options = {}
    if mode == "english":
        options["record" if recording.record else "replay"] = recording.path.parent
    lines = ingest(corpus / "meetings", args.store, role=config.models["embed"],
                   config=config, **options)
    if mode == "english" and not any(line.startswith("translations failed: 0,") for line in lines):
        raise ValueError("failed utterance translation")

    # Query preparation normally falls back to the original on provider errors.
    # A missing or invalid reply must invalidate the run, even on that path.
    failures = []
    live = translation.translate

    def translate(config, text, language):
        key = role_chat.replay_key("translate", translation._model(config),
                                   translation.messages(text, language))
        failures.append(key)
        if recording.record and key not in recording.replies:
            recording.save(key, live(config, text, language), config)
        reply = recording.replies[key]
        if not translation._valid(reply, text):
            raise ValueError("invalid question translation")
        failures.pop()
        return reply

    filters = Filters()
    prepared = retrieval_eval._prepare(config, args, filters)
    with patch.object(translation, "translate", translate):
        report = retrieval_eval._evaluate(config, prepared, gold, filters, args, set(), None)
    if failures:
        raise ValueError("missing or invalid question translation")
    return report


def run(corpus, replies, *, record):
    english = retrieval_eval.read_gold(corpus / "retrieval-gold.jsonl")
    other = retrieval_eval.read_gold(corpus / "retrieval-gold-other-language.jsonl")
    if record and (replies / "replies.jsonl").exists():
        raise ValueError("record requires a fresh directory")
    recording = role_chat.Recording(replies, record)
    embedder = "model2vec" if record else "hash"
    with tempfile.TemporaryDirectory() as temp:
        reports = {
            mode: evaluate(corpus, english + other, Path(temp), embedder, mode, recording)
            for mode in MODES
        }
    return grouped(english, other, reports)


def grouped(english, other, reports):
    scores = {mode: questions(reports[mode]) for mode in MODES}
    ids = {row["qid"] for row in english + other}
    if len(ids) != len(english) + len(other) or any(rows.keys() != ids for rows in scores.values()):
        raise ValueError("question sets differ")
    groups = defaultdict(list)
    for row in english:
        groups["English"].append(row["qid"])
        for tag in row["tags"]:
            groups[f"tag: {tag}"].append(row["qid"])
    for row in other:
        groups[f"language: {row['language']}"].append(row["qid"])
    result = {}
    for group, members in sorted(groups.items()):
        values = {
            mode: [number(rows[qid]["recall@5"]) for qid in sorted(members)]
            for mode, rows in scores.items()
        }
        gain, low, high = bootstrap([
            e - m for e, m in zip(values["english"], values["multilingual"], strict=True)
        ])
        result[group] = {
            "n": len(members), **{mode: mean(data) for mode, data in values.items()},
            "gain": float(gain), "lower": float(low), "upper": float(high),
        }
    return result


def check_floors(actual, baseline):
    if not actual or actual.keys() != baseline.keys():
        raise ValueError("missing or extra benchmark groups")
    for group, values in actual.items():
        for mode in MODES:
            measured = number(values[mode])
            expected = number(baseline[group][mode])
            if not 0 <= expected <= 1 or not 0 <= measured <= 1:
                raise ValueError("invalid recall@5")
            if Decimal(str(expected)) - Decimal(str(measured)) > Decimal("0.02"):
                raise ValueError(f"{group} {mode} recall@5 fell from {expected} to {measured}")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metadata(replies):
    inputs = sorted((CORPUS / "meetings").iterdir()) + sorted(CORPUS.glob("retrieval-gold*.jsonl"))
    return {
        "date": date.today().isoformat(),
        "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
        "python": platform.python_version(),
        "packages": {name: version(name) for name in (
            "duckdb", "numpy", "py3langid", "model2vec", "torch", "transformers", "sentencepiece"
        )},
        "translator": f"{local_translation.LOCAL_MODEL_ID}@{local_translation.LOCAL_REVISION}",
        "adapter": local_translation.ADAPTER_VERSION,
        "embedder": f"{embeddings.MODEL_ID}@{embeddings.REVISION}",
        "commands": COMMANDS,
        "inputs_sha256": {str(path.relative_to(ROOT)): digest(path) for path in inputs},
        "replies_sha256": digest(replies / "replies.jsonl"),
    }


def render(report):
    runs = report["runs"]
    losses = [name for name, groups in runs.items() if groups["English"]["lower"] < -0.02]
    intro = "English remains the default for new stores."
    if losses:
        intro += (f" The English-question lower bound fell below -0.02 with {', '.join(losses)}."
                  " Follow-up needed to investigate the loss.")
    info = report["metadata"]
    lines = [
        "# Retrieval by language mode", "", intro, "",
        ("Each pair uses the same questions, meetings and embedder. Gain is English-mode"
         " recall@5 minus multilingual recall@5, averaged over questions. The 95% interval"
         " uses 10,000 paired bootstrap resamples with seed 0 and the 2.5th and 97.5th percentiles."),
        "", f"Measured {info['date']} on {info['platform']} with Python {info['python']}.",
        f"Translator `{info['translator']}` (adapter {info['adapter']}).",
        f"Cached embedder `{info['embedder']}`. The hash run replays recorded translations.",
        "", "Versions " + ", ".join(f"{name} {v}" for name, v in info["packages"].items()) + ".",
        "The JSON report lists SHA-256 hashes for all inputs and recorded replies.",
    ]
    if any(groups.get("tag: time", {}).get("gain", 0) < 0 for groups in runs.values()):
        lines.extend(["", "Milestone 14 will address the recall@5 loss for the `time` tag."])
    for name, groups in runs.items():
        lines.extend([
            "", f"## {name}", "", f"`{info['commands'][name]}`", "",
            "| Questions | Count | Multilingual recall@5 | English recall@5 | Gain | 95% interval |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ])
        for group, row in groups.items():
            lines.append(
                f"| {group} | {row['n']} | {row['multilingual']:.6f} | {row['english']:.6f}"
                f" | {row['gain']:+.6f} | [{row['lower']:+.6f}, {row['upper']:+.6f}] |"
            )
    return "\n".join(lines) + "\n"


def publish(report):
    AUDIT.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    AUDIT.with_suffix(".md").write_text(render(report))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["record", "replay"])
    args = parser.parse_args()
    if args.action == "record":
        if any(os.getenv(key) != "1" for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")):
            parser.error("record requires offline model caches")
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            result = run(CORPUS, Path(temp), record=True)
            replay = run(CORPUS, Path(temp), record=False)
            report = {"metadata": metadata(Path(temp)), "runs": {"model2vec": result, "hash": replay}}
            REPLIES.mkdir(parents=True, exist_ok=True)
            (Path(temp) / "replies.jsonl").replace(REPLIES / "replies.jsonl")
        publish(report)
    else:
        actual = run(CORPUS, REPLIES, record=False)
        check_floors(actual, json.loads(AUDIT.with_suffix(".json").read_text())["runs"]["hash"])
        print(json.dumps(actual, indent=2))


if __name__ == "__main__":
    main()
