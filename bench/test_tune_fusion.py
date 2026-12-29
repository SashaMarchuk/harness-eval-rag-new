import json

import pytest
from tune_fusion import GRID, evaluate, folds, objective, tune


def rows(count, target):
    return [
        {"qid": str(i), "relevant": [{"meeting_id": str(i)}],
         "recalls": {**{weight: float(weight == target) for weight in GRID}, "rrf": 0}}
        for i in range(count)
    ]


def test_paired_folds():
    sets = {"BEN-001": rows(5, 0), "QMSum": rows(20, 1)}
    assert objective(sets, 0) == objective(sets, 1) == (0, 0.5)
    report, held = tune(sets)
    assert report["default_weight"] == 1
    assert len(report["folds"]) == 5
    assert all(fold["weight"] == 1 for fold in report["folds"])
    assert all(len(held[name]) == len(data) for name, data in sets.items())
    assert all(len(grid) == 11 for grid in report["mean_recall@5"].values())
    assert json.dumps(report) == json.dumps(tune(sets)[0])


def test_smaller_gain_wins():
    sets = {"BEN-001": rows(5, 0), "QMSum": rows(5, 1)}
    for data in sets.values():
        for row in data:
            row["relevant"] *= 10
            row["recalls"]["rrf"] = 0.1
            row["recalls"][0.5] = 0.2
    assert tune(sets)[0]["default_weight"] == 0.5


def test_equal_gains_choose_larger_weight():
    sets = {"BEN-001": rows(5, 0), "QMSum": rows(5, 1)}
    for name, data in sets.items():
        for row in data:
            row["relevant"] *= 10
            recalls = (0, 0.1, 0.3) if name == "BEN-001" else (0.5, 0.8, 0.6)
            row["recalls"].update(zip(("rrf", 0, 1), recalls, strict=True))
    report, _ = tune(sets)
    assert all(fold["weight"] == 1 for fold in report["folds"])
    assert report["default_weight"] == 1


def test_connected_groups():
    data = rows(10, 1)
    data[0]["relevant"].extend(data[1]["relevant"])
    data[1]["relevant"].extend(data[2]["relevant"])
    parts = folds(data)
    assert parts[0] == parts[1] == parts[2]
    assert set(parts) == set(range(5))


def test_hash_repeatable(tmp_path):
    source = tmp_path / "meetings"
    source.mkdir()
    data = rows(5, 0)
    for row in data:
        (source / f"{row['qid']}.txt").write_text("The launch is tomorrow.")
        row["query"] = "When is the launch?"
        row["relevant"][0].update(first=1, last=1)
    reports = []
    for i in range(2):
        results = list(evaluate(source, tmp_path / str(i), data, "hash"))
        output = tmp_path / f"run-{i}.json"
        output.write_text(json.dumps(tune({"BEN-001": results, "QMSum": results})[0]))
        reports.append(output.read_bytes())
    assert reports[0] == reports[1]


def test_model_requires_offline_cache(tmp_path, monkeypatch):
    from compare import ranking_report
    from tune_fusion import datasets

    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    with pytest.raises(SystemExit, match="HF_HUB_OFFLINE=1"):
        datasets(tmp_path, "model2vec")
    with pytest.raises(SystemExit, match="HF_HUB_OFFLINE=1"):
        ranking_report(tmp_path)


def test_bad_digest(tmp_path):
    from tune_fusion import datasets

    for name in ("val", "test"):
        (tmp_path / f"{name}.jsonl").write_bytes(b"bad")
    with pytest.raises(ValueError, match="digest"):
        datasets(tmp_path, "hash")


def test_default_weight_tie():
    from tune_fusion import default_weight

    assert default_weight([{"weight": w} for w in (0.1, 0.1, 0.3, 0.3, 0.8)]) == 0.3


def test_other_meeting_competes_for_top_five(tmp_path):
    import hashlib
    from unittest.mock import patch

    from tune_fusion import datasets

    def meeting(words):
        return {
            "meeting_transcripts": [
                {"speaker": f"Speaker {i}", "content": word.strip()} for i, word in enumerate(words)
            ],
            "specific_query_list": [{
                "query": "launch",
                "relevant_text_span": [["1", "1"]],
            }],
        }

    files = {
        "val": meeting(["launch " + "orchard " * 119]),
        "test": meeting(["launch " * 150] * 8),
    }
    digests = {}
    for split, item in files.items():
        raw = json.dumps(item).encode()
        (tmp_path / f"{split}.jsonl").write_bytes(raw)
        digests[split] = hashlib.sha256(raw).hexdigest()
    (tmp_path / "val-1.json").write_text(json.dumps({
        "segments": [{"speaker": "A", "text": files["val"]["meeting_transcripts"][0]["content"]}]
    }))
    with patch("qmsum.FILES", digests), patch("tune_fusion.read_gold", return_value=[]):
        shared = datasets(tmp_path, "hash")["QMSum"]
    assert len(shared) == 2
    single = next(evaluate(tmp_path / "val-1.json", tmp_path / "single", [shared[0]], "hash"))
    assert single["recalls"][1] == 1
    assert shared[0]["recalls"][1] == 0
    assert shared[1]["recalls"][1] == 1
