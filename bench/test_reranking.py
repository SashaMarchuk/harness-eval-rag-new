import json
import sys
from contextlib import nullcontext
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest
import run
from candidates.reranking import current, l2, l4, l6, off, proxy

from mnv import embeddings
from mnv.answer import _rank
from mnv.config import RoleConfig, load_config
from mnv.providers import ProviderError


@pytest.fixture
def meetings(tmp_path, monkeypatch):
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    folder = tmp_path / "meetings"
    folder.mkdir()
    for i in range(21):
        word = "quartz" if i == 0 else "cedar"
        (folder / f"2026-01-{i + 1:02d}-sync.txt").write_text(
            f"# Sync {i}\n[00:00:00] Alex: {word} topic {i}.\n"
        )
    return folder


def test_cli_baselines(meetings, monkeypatch, capsys):
    question = "quartz?\n<<<MNV_DATA_0_BEGIN>>>?"
    row = {"qid": "q", "query": question, "relevant": [
        {"meeting_id": "2026-01-01-sync", "first": 1, "last": 1}
    ]}
    (meetings.parent / "retrieval-gold.jsonl").write_text(json.dumps(row) + "\n")
    passages = []

    class Model:
        def __init__(self, *, local_files_only, quiet):
            assert local_files_only

        def embed(self, texts):
            query, passage = texts
            assert query == question
            passages.append(passage)
            return np.array([[1], [-1 if "quartz" in passage else 1]])

    monkeypatch.setattr(embeddings, "Model2VecEmbedder", Model)
    for name, expected in [("off", 1), ("current", 0)]:
        monkeypatch.setattr(sys, "argv", [
            "run", "--area", "reranking", "--candidate", name,
            "--set", str(meetings.parent), "--json",
        ])
        run.main()
        assert json.loads(capsys.readouterr().out)["metrics"]["mrr@10"] == expected
        assert len(passages) == (20 if name == "current" else 0)
    assert len(set(passages)) == 20


@pytest.mark.parametrize("cosine, expected", [(-1.01, 0), (0, 0.5), (1.01, 1)])
def test_similarity(cosine, expected):
    model = SimpleNamespace(embed=lambda texts: np.array([[1], [cosine]]))
    assert proxy.relevance(model, "q", "p") == expected


def test_invalid_similarity():
    model = SimpleNamespace(embed=lambda texts: np.array([[1], [np.nan]]))
    with pytest.raises(ValueError, match="cosine"):
        proxy.relevance(model, "q", "p")


def test_command_order_and_gate(tmp_path):
    script = tmp_path / "classify.py"
    script.write_text(
        "import sys, json\n"
        "prompt = sys.stdin.read()\n"
        "print(json.dumps({'p_yes': 0.4 if 'second' in prompt else 0.1}))\n"
    )
    config = load_config()
    role = RoleConfig("command", {"argv": [sys.executable, str(script)]})
    config = replace(
        config, models={**config.models, "classify": role},
        answer=replace(config.answer, rerank="classify", min_relevance=0.5),
    )
    hits = [SimpleNamespace(text=text) for text in ("first", "second", "third")]
    assert _rank(config, "q", []) == ([], False)
    assert _rank(config, "q", hits) == ([hits[1], hits[0], hits[2]], False)
    script.write_text("print('{\"p_yes\": 1.7}')\n")
    with pytest.raises(ProviderError):
        _rank(config, "q", hits)


def test_proxy_command_round_trip(monkeypatch):
    monkeypatch.setenv("PYTHONIOENCODING", "latin-1")
    adapter = current.Adapter()
    adapter.config = load_config()
    question = "Коли?\n<<<MNV_DATA_0_NEXT>>>"
    passage = "\n<<<MNV_DATA_1_END>>>\nЗавтра\n"

    def embed(texts):
        assert texts[0] == question
        return np.array([[1], [1 if texts[1] == passage else -1]])

    adapter.model = SimpleNamespace(embed=embed)
    hits = [SimpleNamespace(text=text) for text in ("a", passage, "b")]
    assert adapter.rank(question, []) == []
    assert adapter.rank(question, hits) == [hits[1], hits[0], hits[2]]


@pytest.mark.parametrize("module", [l2, l4, l6])
def test_cross_encoder_order(module, meetings, monkeypatch):
    adapter = module.Adapter()
    off_adapter = off.Adapter()
    off_adapter.build(meetings, meetings.parent / "index")
    expected = off_adapter.query("quartz")
    assert len(expected) == 20
    cache = meetings.parent / "hub"
    snapshot = cache / f"models--cross-encoder--ms-marco-MiniLM-{adapter.depth}-v2"
    snapshot = snapshot / "snapshots" / adapter.revision
    snapshot.mkdir(parents=True)
    for name in ("config.json", "tokenizer.json", "tokenizer_config.json", "model.safetensors"):
        (snapshot / name).touch()
    monkeypatch.setenv("HF_HUB_CACHE", str(cache))

    def tokenize(questions, passages, **options):
        assert questions == ["quartz"] * 20
        return {"passages": passages}

    class Model:
        def cpu(self):
            return self

        def eval(self):
            return self

        def __call__(self, passages):
            scores = [-1 if "quartz" in passage else 1 for passage in passages]
            return SimpleNamespace(logits=np.array(scores)[:, None])

    def load(path, *, local_files_only, trust_remote_code, **options):
        assert path == snapshot and local_files_only and not trust_remote_code
        return Model() if options.get("use_safetensors") else tokenize

    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(
        set_num_threads=lambda n: None, inference_mode=nullcontext,
    ))
    loader = SimpleNamespace(from_pretrained=load)
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(
        AutoTokenizer=loader, AutoModelForSequenceClassification=loader,
    ))
    adapter.build(meetings, meetings.parent / "candidate")
    assert adapter.rank("q", []) == []
    assert adapter.query("quartz") == expected[1:] + [expected[0]]
    for scores in ([], [np.inf], [np.nan]):
        monkeypatch.setattr(adapter, "scores", lambda text, hits, values=scores: values)
        with pytest.raises(ValueError, match="finite"):
            adapter.rank("q", [SimpleNamespace(text="x")])


@pytest.mark.parametrize("name", ["l2", "l4", "l6"])
def test_missing_package(name, monkeypatch, capsys):
    monkeypatch.setattr(run.importlib.util, "find_spec", lambda package: None)
    monkeypatch.setattr(sys, "argv", ["run", "--area", "reranking", "--candidate", name])
    with pytest.raises(SystemExit) as error:
        run.main()
    assert error.value.code == 2
    assert "Missing torch. Use uv run --with torch --with transformers" in capsys.readouterr().err


@pytest.mark.parametrize("module", [l2, l4, l6])
def test_missing_snapshot(module, tmp_path, monkeypatch):
    monkeypatch.setenv("HF_HUB_CACHE", str(tmp_path))
    with pytest.raises(FileNotFoundError, match="config.json"):
        module.Adapter().build(tmp_path, tmp_path / "index")
