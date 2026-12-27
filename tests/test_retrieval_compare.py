"""Offline CLI coverage for EVAL-007."""

import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from mnv import semantic, store
from mnv.cli import main
from mnv.embeddings import Model2VecEmbedder

EVAL = ["eval", "retrieval", "--gold", "gold.jsonl"]
COMPARE = [*EVAL, "--compare", "a.yaml", "b.yaml"]


class ScriptedEmbedder:
    name = Model2VecEmbedder.name
    dimension = Model2VecEmbedder.dimension

    def __init__(self, **kwargs):
        pass

    def embed(self, texts):
        vectors = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for vector, text in zip(vectors, texts, strict=True):
            vector[int("pear" in text or text == "fruit")] = 1
        return vectors

    def embed_query(self, text):
        return self.embed([text])[0]


@pytest.fixture
def stores(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("MNV_EMBEDDER", raising=False)
    monkeypatch.setattr("mnv.embeddings.Model2VecEmbedder", ScriptedEmbedder)
    Path("data").mkdir()
    for name, word in (("a", "apple"), ("b", "pear")):
        Path(f"data/{name}.txt").write_text(f"[00:00:01] Ada: {word}\n")
    for name, embedder in (("a", "hash"), ("b", "model2vec")):
        Path(f"{name}.yaml").write_text(
            f"index_dir: {name}\nmodels:\n  embed:\n    type: {embedder}\n"
        )
        assert main(["ingest", "data", "--store", name, "--embedder", embedder]) == 0
    capsys.readouterr()
    rows = [
        {"qid": "one", "query": "fruit", "relevant": [{"meeting_id": "b", "first": 1, "last": 1}]},
        {"qid": "two", "query": "unknown", "relevant": []},
    ]
    Path("gold.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))


def _run(capsys, args):
    code = main(args)
    out, err = capsys.readouterr()
    assert (code, err) == (0, "")
    return json.loads(out) if "--json" in args else out


def test_compare_matches_separate_runs(stores, capsys):
    options = ["--k", "1", "5"]
    runs = [
        _run(capsys, [*EVAL, "--config", filename, *options, "--json"])
        for filename in ("a.yaml", "b.yaml")
    ]
    report = _run(capsys, [*COMPARE, *options, "--json"])
    a, b = runs
    assert report["a"] == a
    assert report["b"] == b
    assert a["config_hash"] != b["config_hash"]
    assert a["n"] == b["n"] == 2
    assert a["excluded"] == b["excluded"] == dict.fromkeys(a["metrics"], 1)
    expected = {key: b["metrics"][key] - value for key, value in a["metrics"].items()}
    assert report["difference"] == pytest.approx(expected)
    assert expected["recall@1"] == 1

    text = _run(capsys, [*COMPARE, *options])
    assert "a.yaml" in text and "b.yaml" in text and "B minus A" in text
    for key, difference in expected.items():
        line = next(line for line in text.splitlines() if key in line)
        assert f"{a['metrics'][key]:.2f}" in line
        assert f"{b['metrics'][key]:.2f}" in line
        assert f"{difference:.2f}" in line


def _unexpected(*args, **kwargs):
    pytest.fail("unexpected build or embedding call")


def test_compare_dry_run(stores, monkeypatch, capsys):
    monkeypatch.setattr(semantic, "get_embedder", _unexpected)
    report = _run(capsys, [*COMPARE, "--dry-run", "--limit", "1", "--json"])
    for side in ("a", "b"):
        assert report[side]["n"] == 1
        assert report[side]["calls"] == {"embed": 1}


@pytest.mark.parametrize("side", ["a", "b"])
@pytest.mark.parametrize("case", ["missing", "empty", "collection", "implicit"])
def test_compare_missing_store(stores, monkeypatch, capsys, side, case):
    filename = f"{side}.yaml"
    if case == "empty":
        Path("absent").mkdir()
    if case == "implicit":
        shutil.copytree("a", "index")
        Path(filename).write_text("models:\n  embed:\n    type: hash\n")
    elif case == "collection":
        Path(filename).write_text(f"index_dir: {side}\ncollections:\n  team: {{}}\n")
    else:
        Path(filename).write_text("index_dir: absent\n")
    before = set(Path.cwd().rglob("*"))
    monkeypatch.setattr(store, "ingest", _unexpected)
    monkeypatch.setattr(semantic, "get_embedder", _unexpected)
    assert main(COMPARE) == 1
    out, err = capsys.readouterr()
    assert out == ""
    (line,) = err.splitlines()
    assert filename in line
    assert set(Path.cwd().rglob("*")) == before


@pytest.mark.parametrize("options", [
    ["--config", "cred.yaml"],
    ["--compare", "cred.yaml", "other.yaml"],
    ["--compare", "other.yaml", "cred.yaml"],
])
def test_eval_usage_error_hides_configured_credentials(tmp_path, monkeypatch, capsys, options):
    monkeypatch.chdir(tmp_path)
    value = "synthetic-private-value"
    monkeypatch.setenv("TEST_KEY", value)
    Path("cred.yaml").write_text(
        "models:\n  answer:\n    type: openai\n    model: test\n"
        "    base_url: https://example.test/v1\n    api_key_env: TEST_KEY\n"
    )
    Path("other.yaml").write_text("{}")
    with pytest.raises(SystemExit) as error:
        main([*EVAL, *options, "--type", value])
    assert error.value.code == 2
    output = capsys.readouterr()
    assert value not in output.out + output.err
    assert output.err == "mnv: error: invalid evaluation arguments. Check mnv eval --help.\n"


@pytest.mark.parametrize(("gold", "first", "second", "expected"), [
    ("synthetic-private-value.jsonl", "cred.yaml", "other.yaml", "<redacted>"),
    ("synthetic-private-value.jsonl", "other.yaml", "cred.yaml", "<redacted>"),
    ("gold.jsonl", "synthetic-private-value.yaml", "cred.yaml", "A ("),
    ("gold.jsonl", "synthetic-private-value.yaml", "other.yaml", "A ("),
])
def test_compare_redacts_early_file_errors(tmp_path, monkeypatch, capsys, gold, first, second, expected):
    monkeypatch.chdir(tmp_path)
    value = "synthetic-private-value"
    monkeypatch.setenv("TEST_KEY", value)
    models = (
        "models:\n  answer:\n    type: openai\n    model: test\n"
        "    base_url: https://example.test/v1\n    api_key_env: TEST_KEY\n"
    )
    Path("cred.yaml").write_text("index_dir: a\n" + models)
    if second == "other.yaml" and first == f"{value}.yaml":
        Path(first).write_text(models)
    Path("other.yaml").write_text("index_dir: b\n")
    assert main(["eval", "retrieval", "--gold", gold, "--compare", first, second]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    (line,) = err.splitlines()
    assert value not in line
    assert expected in line


@pytest.mark.parametrize("owner", ["a", "b"])
def test_compare_redacts_both_configs(stores, monkeypatch, capsys, owner):
    monkeypatch.setenv("TEST_KEY", "synthetic-private-value")
    Path("b.yaml").write_text("index_dir: synthetic-private-value\n")
    config = Path(f"{owner}.yaml")
    if owner == "b":
        config.write_text(config.read_text() + "models:\n")
    config.write_text(
        config.read_text()
        + "  summarize:\n    type: openai\n    model: test\n"
        + "    base_url: https://example.test/v1\n    api_key_env: TEST_KEY\n"
    )
    assert main(COMPARE) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert len(err.splitlines()) == 1
    assert "synthetic-private-value" not in err
