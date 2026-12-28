"""Check the local translator against the published measurements without loading models."""

import hashlib
import json
import math
from pathlib import Path
from statistics import mean

import pytest

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "bench/results/translation"
MANIFEST = json.loads((ROOT / "bench/translation_inputs.json").read_text())
CASES = (ROOT / "tests/eval/translation/cases.json").read_bytes()
LANGUAGES = ("es", "fr", "de", "uk")


def select(records):
    eligible = [record for record in records if 100 * record["kept"] >= 95 * record["total"]]
    if not eligible:
        raise ValueError("no eligible model")

    def rank(record):
        return mean(record["scores"].values()), -record["download_bytes"]

    winner = max(eligible, key=rank)
    if sum(rank(record) == rank(winner) for record in eligible) != 1:
        raise ValueError("unresolved tie")
    return winner


def records():
    results = {p.stem: json.loads(p.read_text()) for p in RESULTS.glob("*.json")}
    candidates = MANIFEST["candidates"]
    assert len(results) == len(candidates) >= 3
    assert set(results) == {c["id"] for c in candidates}
    assert len({r["model"] for r in results.values()}) == len(results)
    baseline = results[candidates[0]["id"]]
    for candidate in candidates:
        record = results[candidate["id"]]
        for key in ("id", "model", "revision", "license"):
            assert record[key] == candidate[key]
        for key in ("metric", "runtime", "words"):
            assert record[key] == baseline[key]
        assert record["runtime"]["device"] == "cpu"
        assert record["inputs"] == {
            "cases": hashlib.sha256(CASES).hexdigest(),
            "dataset": {k: v["sha256"] for k, v in MANIFEST["dataset"]["files"].items()},
            "model": {k: v["sha256"] for k, v in candidate["files"].items()},
        }
        assert record["download_bytes"] == sum(f["bytes"] for f in candidate["files"].values())
        assert set(record["scores"]) == set(LANGUAGES)
        assert all(0 <= score <= 100 for score in record["scores"].values())
        assert record["total"] == sum(len(c["protected"]) for c in json.loads(CASES))
        assert type(record["kept"]) is type(record["total"]) is int
        assert 0 <= record["kept"] <= record["total"] and record["total"] > 0
        assert type(record["words"]) is int and record["words"] > 0
        assert math.isfinite(record["elapsed_seconds"]) and record["elapsed_seconds"] > 0
        assert record["seconds_per_1000_words"] == record["elapsed_seconds"] * 1000 / record["words"]
    return list(results.values())


def test_choice_follows_results():
    results = records()
    winner = select(results)
    from mnv.local_translation import LOCAL_MODEL_ID, LOCAL_REVISION

    assert (LOCAL_MODEL_ID, LOCAL_REVISION) == (winner["model"], winner["revision"])
    audit = (ROOT / "docs/audit/translation.md").read_text()
    readme = (ROOT / "README.md").read_text()
    config = readme.partition("\n## Configuration\n")[2].split("\n## ", 1)[0]
    pin = (
        f'| `models.translate` | Planned | `local` | `{LOCAL_MODEL_ID}` at `{LOCAL_REVISION}` '
        f'({winner["download_bytes"]:,} bytes) |'
    )
    assert config.splitlines().count(pin) == 1
    assert f"Selected `{LOCAL_MODEL_ID}` at `{LOCAL_REVISION}`." in audit
    for record in results:
        scores = record["scores"]
        kept, total = record["kept"], record["total"]
        row = [
            f'`{record["model"]}`',
            f'`{record["revision"]}`',
            record["license"],
            *(f"{scores[k]:.4f}" for k in LANGUAGES),
            f"{mean(scores.values()):.4f}",
            f"{kept}/{total}",
            f"{kept / total:.2%}",
            f'{record["seconds_per_1000_words"]:.2f}',
            f'{record["download_bytes"]:,}',
        ]
        assert "| " + " | ".join(row) + " |" in audit


def test_protected_tokens():
    winner = select(records())
    assert winner["total"] > 0
    assert 100 * winner["kept"] >= 95 * winner["total"]


def test_selection_boundaries():
    larger = {"scores": dict.fromkeys(LANGUAGES, 50), "kept": 19, "total": 20, "download_bytes": 200}
    smaller = dict(larger, download_bytes=100)
    rejected = dict(smaller, kept=18, scores=dict.fromkeys(LANGUAGES, 99))
    assert select([larger, smaller, rejected]) is smaller
    better = dict(larger, scores={**larger["scores"], "uk": 50.00001})
    assert select([better, smaller]) is better
    with pytest.raises(ValueError, match="no eligible"):
        select([rejected])
    with pytest.raises(ValueError, match="tie"):
        select([larger, larger])


def test_repeat_evidence():
    winner = select(records())
    audit = (ROOT / "docs/audit/translation.md").read_text()
    assert winner["command"] + " --output-dir " in audit
    assert f'| Original | {winner["elapsed_seconds"]:.6f} |' in audit
