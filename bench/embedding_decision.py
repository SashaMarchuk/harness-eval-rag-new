"""Replay pinned embedding candidates with the default ranking and paired questions."""
import argparse
import hashlib
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from statistics import mean
from types import SimpleNamespace
from unittest.mock import patch

import qmsum
import tune_fusion
from candidates.embeddings import potion_base_32m, potion_multilingual_128m, potion_retrieval_32m
from candidates.embeddings.static import Encoder
from compare import bootstrap, questions

from mnv import embeddings, retrieval_eval, role_chat, semantic, store
from mnv.config import Config, RoleConfig
from mnv.find import Filters
from mnv.retrieval_eval import read_gold

BASE = "current"
CANDIDATES = {
    BASE: (embeddings.MODEL_ID, embeddings.REVISION),
    **{
        module.__name__.split(".")[-1]: (module.Adapter.model, module.Adapter.revision)
        for module in (potion_retrieval_32m, potion_base_32m, potion_multilingual_128m)
    },
}


def groups(gold, other, real):
    result = {"BEN-001": [], "BEN-007": [], "same-language": [], "QMSum": []}
    for row in gold:
        qid = row["qid"]
        result["BEN-001"].append(qid)
        if "cross-language" not in row["tags"]:
            result["same-language"].append(qid)
        for tag in row["tags"]:
            result.setdefault(tag, []).append(qid)
    for row in other:
        result["BEN-007"].append(row["qid"])
        result.setdefault(row["language"], []).append(row["qid"])
    result["pool"] = result["cross-language"] + result["BEN-007"]
    result["QMSum"] = [row["qid"] for row in real]
    for key, n in (("BEN-001", 240), ("cross-language", 54), ("same-language", 186),
                   ("BEN-007", 60), ("pool", 114), ("QMSum", 481)):
        if len(set(result[key])) != n or len(result[key]) != n:
            raise ValueError(f"wrong question count for {key}")
    return result


def compare(reference, candidate, members):
    if reference.keys() != candidate.keys() or not set(members) <= reference.keys():
        raise ValueError("questions differ")
    left = [reference[qid] for qid in sorted(members)]
    right = [candidate[qid] for qid in sorted(members)]
    gain, low, high = bootstrap([b - a for a, b in zip(left, right, strict=True)])
    return {"recall": mean(right), "gain": gain, "lower": low, "upper": high}


def qualifies(mode, rows):
    real = rows["QMSum"]["lower"]
    if mode == "multilingual":
        return rows["pool"]["lower"] > 0 and real > -0.03
    synthetic = rows["BEN-001"]["lower"]
    if max(real, synthetic) <= 0 or min(real, synthetic) <= -0.02:
        return False
    # All three alternatives have larger downloads than the baseline.
    return rows["train"]["lower"] > 0


def paired(reports):
    reference = reports[BASE]
    groups = reference["groups"]
    if any(report["groups"] != groups for report in reports.values()):
        raise ValueError("question groups differ")
    return {
        candidate: {
            group: compare(reference["scores"], report["scores"], members)
            for group, members in groups.items()
        }
        for candidate, report in reports.items()
    }


def winner(mode, results):
    eligible = [name for name, rows in results.items() if qualifies(mode, rows)]
    if not eligible:
        return BASE
    if mode == "multilingual":
        best = max(results[name]["pool"]["gain"] for name in eligible)
        eligible = [name for name in eligible if results[name]["pool"]["gain"] == best]
    if len(eligible) != 1:
        raise ValueError("no unique winner")
    return eligible[0]


@contextmanager
def using_encoder(candidate):
    encoder = Encoder(*CANDIDATES[candidate])
    with (
        patch.object(store, "select_embedder", return_value=("model2vec", encoder)),
        patch.object(store, "get_embedder", return_value=encoder),
        patch.dict(semantic._BACKENDS, {encoder.name: "model2vec"}),
        patch.object(semantic, "get_embedder", return_value=encoder),
    ):
        yield


def measure(candidate, mode, root, gold, real):
    import language_modes

    recording = role_chat.Recording(language_modes.REPLIES, False)
    with using_encoder(candidate):
        report = language_modes.evaluate(
            language_modes.CORPUS, gold, root, "model2vec", mode, recording
        )
        result = {qid: row["recall@5"] for qid, row in questions(report).items()}
        if mode == "multilingual":
            rows = tune_fusion.evaluate(root / "data", root / "real", real, "model2vec", (0.5,))
            for row in rows:
                result[row["qid"]] = row["recalls"][0.5]
        else:
            config = Config(
                {"embed": RoleConfig("model2vec"), "translate": RoleConfig("local")},
                frozenset(), frozenset(), language_mode=mode, mode_explicit=True,
            )
            args = SimpleNamespace(store=root / "real", collection=None, dry_run=False,
                                   stage="retrieval", k=[5])
            lines = store.ingest(root / "data", args.store, role=config.models["embed"], config=config)
            if not any(line.startswith("translations failed: 0,") for line in lines):
                raise ValueError("failed QMSum translation")
            filters = Filters()
            prepared = retrieval_eval._prepare(config, args, filters)
            report = retrieval_eval._evaluate(config, prepared, real, filters, args, set(), None)
            result.update({qid: row["recall@5"] for qid, row in questions(report).items()})
        return result


def training(directory, candidate):
    raw = (directory / "train.jsonl").read_bytes()
    if hashlib.sha256(raw).hexdigest() != qmsum.FILES["train"]:
        raise ValueError("invalid train digest")
    with tempfile.TemporaryDirectory(dir=directory) as temp, using_encoder(candidate):
        root = Path(temp)
        meetings = qmsum.convert(root, {"train": raw})
        real = [row for rows in meetings.values() for row in rows]
        if len(meetings) != 162 or len(real) != 1095:
            raise ValueError("expected 162 meetings and 1095 questions")
        rows = tune_fusion.evaluate(root / "data", root / "real", real, "model2vec", (0.5,))
        scores = {row["qid"]: row["recalls"][0.5] for row in rows}
        if len(scores) != len(real):
            raise ValueError("missing or duplicate questions")
        return {"scores": scores, "bytes": store.store_file(root / "real").stat().st_size}


def main():
    import language_modes

    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("candidate", choices=CANDIDATES)
    parser.add_argument("mode", choices=(*language_modes.MODES, "train"))
    args = parser.parse_args()
    if os.getenv("HF_HUB_OFFLINE") != "1":
        parser.error("use cached models only")
    if args.mode == "train":
        print(json.dumps(training(args.directory, args.candidate), allow_nan=False))
        return
    files = {}
    for split in ("val", "test"):
        raw = (args.directory / f"{split}.jsonl").read_bytes()
        if hashlib.sha256(raw).hexdigest() != qmsum.FILES[split]:
            raise ValueError(f"invalid {split} digest")
        files[split] = raw
    gold = read_gold(language_modes.CORPUS / "retrieval-gold.jsonl")
    other = read_gold(language_modes.CORPUS / "retrieval-gold-other-language.jsonl")
    with tempfile.TemporaryDirectory(dir=args.directory) as temp:
        root = Path(temp)
        meetings = qmsum.convert(root, files)
        if len(meetings) != 70:
            raise ValueError("expected 70 meetings")
        real = [row for rows in meetings.values() for row in rows]
        members = groups(gold, other, real)
        scores = measure(args.candidate, args.mode, root, gold + other, real)
    if set(scores) != set(members["BEN-001"] + members["BEN-007"] + members["QMSum"]):
        raise ValueError("missing scores")
    print(json.dumps({"scores": scores, "groups": members}, allow_nan=False))


if __name__ == "__main__":
    main()
