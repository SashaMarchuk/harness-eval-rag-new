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
    assert objective(sets, 0) == objective(sets, 1) == 0.5
    report, held = tune(sets)
    assert report["default_weight"] == 1
    assert len(report["folds"]) == 5
    assert all(fold["weight"] == 1 for fold in report["folds"])
    assert all(len(held[name]) == len(data) for name, data in sets.items())
    assert all(len(grid) == 11 for grid in report["mean_recall@5"].values())
    assert json.dumps(report) == json.dumps(tune(sets)[0])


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
        reports.append(json.dumps(tune({"BEN-001": results, "QMSum": results})[0]))
    assert reports[0] == reports[1]


def test_bad_digest(tmp_path):
    from tune_fusion import datasets

    for name in ("val", "test"):
        (tmp_path / f"{name}.jsonl").write_bytes(b"bad")
    with pytest.raises(ValueError, match="digest"):
        datasets(tmp_path, "hash")


def test_default_weight_tie():
    from tune_fusion import default_weight

    assert default_weight([{"weight": w} for w in (0.1, 0.1, 0.3, 0.3, 0.8)]) == 0.3
