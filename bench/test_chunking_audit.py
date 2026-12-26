import json
import os
import subprocess
import sys

import run


def test_reference(tmp_path):
    meetings = tmp_path / "meetings"
    meetings.mkdir()
    (meetings / "demo.txt").write_text("Ada: Red apples.\nBen: Green pears.\n")
    row = {
        "qid": "fruit",
        "query": "apples",
        "tags": ["fruit"],
        "language": "en",
        "relevant": [{"meeting_id": "demo", "first": 1, "last": 1}],
    }
    (tmp_path / "retrieval-gold.jsonl").write_text(json.dumps(row))
    config = tmp_path / "config.yaml"
    config.write_text("{}")
    env = dict(os.environ, MNV_CONFIG=str(config), MNV_EMBEDDER="hash", HF_HUB_OFFLINE="1")

    def report(area):
        return json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    "bench/run.py",
                    "--area",
                    area,
                    "--candidate",
                    "current",
                    "--set",
                    str(tmp_path),
                    "--json",
                ],
                env=env,
                cwd=run.ROOT,
            )
        )

    reference, actual = report("embeddings"), report("chunking")
    for result in (reference, actual):
        costs = result.pop("costs")
        assert costs.keys() == {
            "build_seconds",
            "query_p50_ms",
            "query_p95_ms",
            "peak_rss_bytes",
            "extra_bytes",
            "index_bytes",
        }
        assert costs["extra_bytes"] == 0
    assert actual == reference
    assert actual["n"] == 1 and "fruit" in actual["tags"]


import argparse
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from candidates.chunking import fixed, semantic, sentence

from mnv import embeddings, layers
from mnv.config import RoleConfig
from mnv.windows import Record, token_count


def test_helper_is_not_a_candidate(capsys):
    with pytest.raises(SystemExit) as error:
        run.load_adapter(
            SimpleNamespace(area="chunking", candidate="common"), argparse.ArgumentParser()
        )
    assert error.value.code == 2
    assert "unknown candidate" in capsys.readouterr().err


@pytest.fixture
def optional(monkeypatch):
    def split(text, **kwargs):
        assert kwargs["offsets"] and kwargs["token_counter"] is token_count
        return [], [(0, 8), (9, len(text))]

    class Segmenter:
        def __init__(self, **kwargs):
            assert kwargs["char_span"] and not kwargs["clean"]

        def segment(self, text):
            return [SimpleNamespace(end=n) for n in (4, 9, len(text)) if n <= len(text)]

    class SemanticChunker:
        def __init__(self, embedding_model, **kwargs):
            self.model = embedding_model

        def chunk(self, text):
            vectors = self.model.embed_batch([text[:9], text[9:]])
            assert self.model.similarity(*vectors) == 0
            return [SimpleNamespace(end_index=9), SimpleNamespace(end_index=len(text))]

    monkeypatch.setitem(sys.modules, "semchunk", SimpleNamespace(chunk=split))
    monkeypatch.setitem(sys.modules, "pysbd", SimpleNamespace(Segmenter=Segmenter))
    monkeypatch.setitem(sys.modules, "chonkie", SimpleNamespace(SemanticChunker=SemanticChunker))
    monkeypatch.setitem(
        sys.modules, "chonkie.embeddings.base", SimpleNamespace(BaseEmbeddings=object)
    )
    monkeypatch.delenv("MNV_EMBEDDER", raising=False)
    monkeypatch.setattr(embeddings, "Model2VecEmbedder", Mock(side_effect=AssertionError))


@pytest.mark.parametrize(
    "module,expected",
    [
        (fixed, "A: Yes. Yes"),
        (sentence, "A: Yes."),
        (semantic, "A: Yes. Yes."),
    ],
)
def test_boundaries(optional, module, expected):
    records = [Record(0, "A", "Yes. Yes. 你好！"), Record(1, "B", "one two three four five")]
    adapter = module.Adapter()
    adapter.role = RoleConfig("hash")
    build = adapter.build_windows
    assert build([], max_tokens=5, overlap_max_tokens=0) == []
    windows = build(records, max_tokens=5, overlap_max_tokens=0)
    assert windows[0].text == expected
    assert all(token_count(w.text) <= 5 for w in windows)
    assert {i for w in windows for i in w.records} == {0, 1}
    assert all(w.text.startswith("B: ") for w in windows if w.records == (1,))
    assert (
        "".join(w.text.replace("A: ", "").replace("B: ", "").replace(" ", "") for w in windows)
        == "Yes.Yes.你好！onetwothreefourfive"
    )


@pytest.mark.parametrize("module", [fixed, sentence, semantic])
def test_restore_and_missing(module, tmp_path, monkeypatch, capsys):
    original = layers.build_windows
    adapter = module.Adapter()

    def fail(*args, **kwargs):
        assert layers.build_windows == adapter.build_windows
        raise RuntimeError("ingest failed")

    monkeypatch.setattr("candidates.embeddings.current.ingest", fail)
    with pytest.raises(RuntimeError, match="ingest failed"):
        adapter.build(tmp_path, tmp_path / "index")
    assert layers.build_windows is original
    name = module.__name__.split(".")[-1]
    monkeypatch.setattr(run.importlib.util, "find_spec", Mock(return_value=None))
    with pytest.raises(SystemExit) as error:
        run.load_adapter(
            SimpleNamespace(area="chunking", candidate=name), argparse.ArgumentParser()
        )
    assert error.value.code == 2
    assert "uv run --with " + next(iter(module.PACKAGES.values())) in capsys.readouterr().err
