import hashlib
import json
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import duckdb
import pytest

from mnv.retrieval_eval import read_gold

spec = spec_from_file_location("qmsum", Path(__file__).parents[1] / "bench/qmsum.py")
qmsum = module_from_spec(spec)
spec.loader.exec_module(qmsum)


def fixture(monkeypatch, counts):
    files = {}
    for split, count in counts.items():
        meeting = {
            "meeting_transcripts": [
                {"speaker": "A", "content": f"Turn {i}\nword"} for i in range(10)
            ],
            "general_query_list": [{"query": "General"}],
            "specific_query_list": [
                {"query": "Turn", "relevant_text_span": [["3", "7"]]} for _ in range(count)
            ],
        }
        files[split] = json.dumps(meeting).encode()
    monkeypatch.setattr(
        qmsum, "FILES", {split: hashlib.sha256(raw).hexdigest() for split, raw in files.items()}
    )
    monkeypatch.setattr(qmsum, "download", files.__getitem__)
    return files


@pytest.mark.parametrize("save", [False, True])
def test_mapping(monkeypatch, tmp_path, capsys, save):
    fixture(monkeypatch, {"train": 1})
    original = qmsum.evaluate
    paths = []

    def inspect(root, store, gold):
        paths.append(gold)
        (row,) = read_gold(gold)
        assert row["relevant"] == [{"meeting_id": "train-1", "first": 3, "last": 7}]
        with duckdb.connect(str(store / "layers.duckdb"), read_only=True) as db:
            turns = db.execute("SELECT text FROM utterances ORDER BY position").fetchall()
        assert len(turns) == 10
        assert turns[2][0].startswith("Turn 2")
        assert turns[6][0].startswith("Turn 6")
        return original(root, store, gold)

    monkeypatch.setattr(qmsum, "evaluate", inspect)
    assert qmsum.main(["--out", str(tmp_path)] if save else []) == 0
    output = capsys.readouterr().out
    for credit in ("QMSum", "MIT", "AMI", "ICSI", "CC BY 4.0"):
        assert credit in output
    report = json.loads(output.splitlines()[-1])
    assert report["corpus"]["overall"]["recall@10"] == 1
    assert paths and all(not path.exists() for path in paths)
    assert list(tmp_path.iterdir()) == ([tmp_path / "qmsum.json"] if save else [])


def test_checksum_mismatch(monkeypatch, tmp_path, capsys):
    files = fixture(monkeypatch, {"train": 1, "test": 1})
    files["test"] = b"bad"

    def unexpected(*args):
        pytest.fail("Processing before verification")

    monkeypatch.setattr(qmsum, "convert", unexpected)
    monkeypatch.setattr(qmsum, "evaluate", unexpected)
    assert qmsum.main(["--out", str(tmp_path)]) == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "Checksum mismatch: test.jsonl\n"
    assert not list(tmp_path.iterdir())


def test_scopes_and_splits(monkeypatch, capsys):
    counts = {"train": 2, "val": 1, "test": 3}
    files = fixture(monkeypatch, counts)
    meeting = json.loads(files["train"])
    meeting["specific_query_list"][0]["relevant_text_span"].append(["8", "9"])
    files["train"] = json.dumps(meeting).encode()
    qmsum.FILES["train"] = hashlib.sha256(files["train"]).hexdigest()
    original = qmsum.evaluate
    calls = []

    def inspect(root, store, gold):
        with duckdb.connect(str(store / "layers.duckdb"), read_only=True) as db:
            names = {row[0] for row in db.execute("SELECT meeting_id FROM meetings").fetchall()}
        queries = read_gold(gold)
        assert names == {row["relevant"][0]["meeting_id"] for row in queries}
        if "train-1" in names:
            assert len(queries[0]["relevant"]) == 2
        result = original(root, store, gold)
        calls.append((names, result["rows"]))
        return result

    monkeypatch.setattr(qmsum, "evaluate", inspect)
    assert qmsum.main([]) == 0
    report = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert [len(names) for names, _ in calls] == [3, 1, 1, 1]
    expected = [f"{split}-1-{i}" for split, n in counts.items() for i in range(1, n + 1)]
    for scope, batches in (("corpus", calls[:1]), ("meeting", calls[1:])):
        rows = [row for _, batch in batches for row in batch]
        assert [row["qid"] for row in rows] == expected
        for split, count in {**counts, "overall": sum(counts.values())}.items():
            selected = [
                r["metrics"] for r in rows if split == "overall" or r["qid"].startswith(split + "-")
            ]
            metrics, _ = qmsum.aggregate(selected)
            assert report[scope][split] == {"queries": count, **metrics}


@pytest.mark.parametrize("metrics", [{}, {"recall@10": None}, {"recall@10": 0.5}])
def test_incomplete_metrics(metrics):
    with pytest.raises(ValueError):
        qmsum.summarize([{"metrics": metrics}])


def test_audit():
    audit = json.loads(Path("docs/audit/qmsum.json").read_text())
    for model in ("hash", "model2vec"):
        report = audit[model]
        assert report["commit"] == qmsum.COMMIT
        assert report["meetings"] == 232
        assert report["elapsed_seconds"] > 0
        for scope in ("corpus", "meeting"):
            for split, n in {"train": 1095, "val": 237, "test": 244, "overall": 1576}.items():
                row = report[scope][split]
                assert row["queries"] == n
                assert 0 <= row["recall@10"] <= 1


@pytest.mark.parametrize("scope", ["corpus", "meeting"])
@pytest.mark.parametrize("drop, status", [(0.02, 0), (0.020001, 1)])
def test_weekly_audit_boundary(scope, drop, status):
    audit = Path(__file__).parents[1] / "docs/audit/qmsum.json"
    baseline = json.loads(audit.read_text())
    report = json.loads(audit.read_text())["hash"]
    report[scope]["overall"]["recall@10"] -= drop
    assert qmsum.check(report, baseline) == status


@pytest.mark.parametrize("scope", ["corpus", "meeting"])
@pytest.mark.parametrize("value, status", [(0.68, 0), (0.679999, 1), (None, 1), ("0.68", 1)])
def test_weekly(monkeypatch, tmp_path, capsys, scope, value, status):
    fixture(monkeypatch, {"train": 1})
    baseline = {
        "hash": {name: {"overall": {"recall@10": 0.70}} for name in ("corpus", "meeting")},
        "model2vec": {},
    }
    path = tmp_path / "audit.json"
    path.write_text(json.dumps(baseline))
    original = qmsum.benchmark

    def measure(*args):
        report = original(*args)
        report[scope]["overall"]["recall@10"] = value
        return report

    monkeypatch.setattr(qmsum, "benchmark", measure)
    assert qmsum.main(["--embedder", "hash", "--check", str(path)]) == status
    if status:
        assert scope in capsys.readouterr().err
    assert json.loads(path.read_text()) == baseline


@pytest.mark.parametrize("value", [None, -0.1, 1.1, float("nan"), True, "0.7"])
def test_invalid_baseline(value):
    scores = {name: {"overall": {"recall@10": 0.7}} for name in ("corpus", "meeting")}
    assert qmsum.check(scores, {"hash": {}}) == 1
    assert qmsum.check(scores, {"hash": scores}) == 0
    scores["meeting"]["overall"]["recall@10"] = value
    assert qmsum.check(scores, {"hash": scores}) == 1


@pytest.mark.parametrize("alias", ["direct", "symlink", "hardlink"])
def test_preserve_baseline(monkeypatch, tmp_path, alias):
    baseline = tmp_path / "audit" / "qmsum.json"
    baseline.parent.mkdir()
    baseline.write_text("{}")
    monkeypatch.setattr(qmsum, "download", lambda split: pytest.fail("Unexpected download"))
    if alias == "direct":
        monkeypatch.setattr(qmsum, "AUDIT", baseline)
        args = ["--out", str(baseline.parent)]
    else:
        output = tmp_path / "qmsum.json"
        args = ["--out", str(tmp_path), "--check", str(baseline)]
        if alias == "symlink":
            output.symlink_to(baseline)
        else:
            output.hardlink_to(baseline)
    with pytest.raises(SystemExit) as error:
        qmsum.main(args)
    assert error.value.code == 2
    assert baseline.read_text() == "{}"


def test_excluded(monkeypatch, tmp_path):
    fixture(monkeypatch, {"train": 1})
    original = qmsum.evaluate

    def incomplete(*args):
        result = original(*args)
        result["excluded"]["recall@10"] = 1
        return result

    monkeypatch.setattr(qmsum, "evaluate", incomplete)
    with pytest.raises(ValueError, match="Incomplete retrieval report"):
        qmsum.main(["--out", str(tmp_path)])
    assert not list(tmp_path.iterdir())
