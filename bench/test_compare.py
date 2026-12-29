import json
import os
import subprocess
import sys

import numpy as np
import pytest
from compare import compare
from run import METRICS


def report(values, cost):
    return {
        "rows": [{"qid": str(i), "metrics": dict.fromkeys(METRICS, value)}
                 for i, value in enumerate(values)],
        "metrics": dict.fromkeys(METRICS),
        "costs": {"build_seconds": cost, "extra_bytes": 0},
    }


def test_paired():
    a = report([0, 0, 0, None], 2)
    b = report([0, 1, 1, None], 3)
    b["rows"].reverse()
    samples = np.random.default_rng(0).choice([0, 1, 1], (10000, 3)).mean(axis=1)
    low, high = np.percentile(samples, [2.5, 97.5])
    result = compare(a, b)
    for name in METRICS:
        assert f"{name} +0.666667 (95% CI [{low:+.6f}, {high:+.6f}])" in result
    assert "build_seconds +50.00%" in result
    assert "extra_bytes undefined" in result
    assert "build_seconds -33.33%" in compare(b, a)
    assert "-0.666667" in compare(b, a)
    assert "+1.000000 (95% CI [+1.000000, +1.000000])" in compare(
        report([0, 0], 1), report([1, 1], 1)
    )
    assert "recall@5 undefined" in compare(report([None], 1), report([None], 1))


@pytest.mark.parametrize("values", [[0], [0, float("nan")], [0, None]])
def test_invalid(values):
    with pytest.raises(ValueError):
        compare(report([0, 1], 2), report(values, 2))


def test_duplicate():
    a = report([0, 1], 2)
    a["rows"][1]["qid"] = "0"
    with pytest.raises(ValueError, match="duplicate"):
        compare(a, a)


def test_repeatable(tmp_path):
    env = dict(os.environ, MNV_EMBEDDER="hash", HF_HUB_OFFLINE="1")
    env.pop("MNV_CONFIG", None)
    command = [sys.executable, "bench/run.py", "--area", "embeddings", "--candidate", "current", "--json"]
    paths = [tmp_path / name for name in ("a.json", "b.json")]
    for path in paths:
        path.write_bytes(subprocess.check_output(command, env=env))
    cli = [sys.executable, "bench/compare.py", *paths]
    output = subprocess.check_output(cli)
    assert output == subprocess.check_output(cli)
    a, b = [json.loads(path.read_text()) for path in paths]
    for key, value in a["costs"].items():
        expected = f"{(b['costs'][key] - value) / value:+.2%}" if value else "undefined"
        assert f"{key} {expected}".encode() in output


def paired():
    return {
        name: [
            {"qid": str(i), "tags": [tag], "convex": 1, "rrf": 0}
            for i, tag in enumerate(("speaker", "time"))
        ] for name in ("BEN-001", "QMSum")
    }


@pytest.mark.parametrize("index,bound", [(0, -0.02), (1, -0.02), (2, -0.02), (3, 0)])
def test_gate_boundary(monkeypatch, index, bound):
    from compare import ranking

    def check(low):
        values = iter([low if i == index else 1 for i in range(6)])
        monkeypatch.setattr("compare.bootstrap", lambda rows: (1, next(values), 1))
        return ranking(paired())[0]

    assert not check(bound)
    assert check(bound + 0.000001)


def test_gate_pairs():
    from compare import ranking

    data = paired()
    passed, lines = ranking(data)
    assert passed and len(lines) == 6
    assert all("+1.000000" in line for line in lines)
    data["QMSum"][0]["convex"] = 0
    data["QMSum"][1]["convex"] = 0
    assert not ranking(data)[0]
    data["QMSum"].append(data["QMSum"][0])
    with pytest.raises(ValueError, match="duplicate"):
        ranking(data)


def test_modes_measured_again():
    from compare import default_fusion, refresh_modes

    calls = []
    refresh_modes("rrf", default_fusion(False), lambda: calls.append("record"))
    assert not calls
    refresh_modes("rrf", default_fusion(True), lambda: calls.append("record"))
    assert calls == ["record"]
