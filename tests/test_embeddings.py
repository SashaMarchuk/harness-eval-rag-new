import os
import subprocess
import sys

import numpy as np
import pytest

from mnv.embeddings import HashEmbedder, ModelLoadError, get_embedder

BILLING = "Billing bug: customers were charged twice"


def test_hash_vector():
    backend = HashEmbedder()
    rows = backend.embed([BILLING])
    expected = np.zeros(256, dtype=np.float32)
    expected[[54, 83, 191, 236]] = 1
    expected[3] = -1
    expected /= np.sqrt(5)
    assert backend.name == "hash-256-v1"
    assert backend.dimension == 256
    assert rows.shape == (1, 256)
    assert rows.dtype == np.float32
    np.testing.assert_array_equal(rows[0], expected)


def test_hash_batch():
    backend = HashEmbedder()
    stop_words = (
        "a an and are as at be by do for from has have i if in is it its of on or so "
        "that the then this to was we were what when with you"
    )
    rows = backend.embed(["", "!?!", stop_words, "CAFÉ_café bill", "bill", "café"])
    assert backend.embed([]).shape == (0, 256)
    np.testing.assert_array_equal(rows[:3], np.zeros((3, 256)))
    assert np.linalg.norm(rows[5]) == 1
    np.testing.assert_allclose(rows[3], (2 * rows[5] + rows[4]) / np.sqrt(5))


def test_process_repeatability():
    script = (
        "import sys; from mnv.embeddings import HashEmbedder; "
        "sys.stdout.buffer.write(HashEmbedder().embed(sys.argv[1:]).tobytes())"
    )
    for seed in ("12", "53"):
        output = subprocess.check_output(
            [sys.executable, "-c", script, BILLING], env={**os.environ, "PYTHONHASHSEED": seed}
        )
        assert output == HashEmbedder().embed([BILLING]).tobytes()


def test_ordinary_environment():
    assert os.environ["MNV_EMBEDDER"] == "hash"
    assert os.environ["HF_HUB_OFFLINE"] == "1"


@pytest.mark.parametrize("explicit, cache_only", [(True, False), (False, False), (True, True)])
def test_pinned_model_loader(monkeypatch, tmp_path, explicit, cache_only):
    import huggingface_hub
    from model2vec import StaticModel

    calls = []

    class Encoder:
        dim = 256

        def encode(self, texts):
            assert texts == ["the and of", "billing"]
            rows = np.zeros((2, 256))
            rows[0, 5] = 3
            rows[1, 8] = -4
            return rows

    def snapshot(**kwargs):
        calls.append(kwargs)
        return str(tmp_path)

    def load(path, *, force_download):
        calls.append((path, force_download))
        return Encoder()

    monkeypatch.setattr(huggingface_hub, "snapshot_download", snapshot)
    monkeypatch.setattr(StaticModel, "from_pretrained", load)
    if not explicit:
        monkeypatch.delenv("MNV_EMBEDDER")
    options = {"local_files_only": True} if cache_only else {}
    backend = get_embedder("model2vec" if explicit else None, **options)
    revision = "bf8b056651a2c21b8d2565580b8569da283cab23"
    assert calls == [
        {"repo_id": "minishlab/potion-base-8M", "revision": revision, "local_files_only": cache_only,
         "tqdm_class": None,
         "allow_patterns": ["config.json", "model.safetensors", "tokenizer.json", "modules.json"]},
        (str(tmp_path), False),
    ]
    assert backend.name == f"model2vec:minishlab/potion-base-8M@{revision}"
    assert backend.dimension == 256
    assert backend.embed([]).shape == (0, 256)
    rows = backend.embed(["", "the and of", "!?!", "billing"])
    expected = np.zeros((4, 256), dtype=np.float32)
    expected[1, 5], expected[3, 8] = 1, -1
    assert rows.dtype == np.float32
    np.testing.assert_array_equal(rows, expected)


def test_backend_selection(monkeypatch):
    assert isinstance(get_embedder(), HashEmbedder)
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    assert isinstance(get_embedder("hash"), HashEmbedder)
    with pytest.raises(ValueError, match="Unknown embedder"):
        get_embedder("")
    monkeypatch.setenv("MNV_EMBEDDER", "bert")
    with pytest.raises(ValueError, match="Unknown embedder"):
        get_embedder()


@pytest.mark.parametrize("stage", ["snapshot", "weights"])
def test_loader_failure(monkeypatch, stage):
    import huggingface_hub
    from model2vec import StaticModel

    def fail(*args, **kwargs):
        raise OSError("detail\nsecond line")

    monkeypatch.setattr(huggingface_hub, "snapshot_download",
                        fail if stage == "snapshot" else lambda **kw: "/snapshot")
    monkeypatch.setattr(StaticModel, "from_pretrained", fail)
    with pytest.raises(ModelLoadError) as error:
        get_embedder("model2vec")
    assert str(error.value).splitlines() == ["Could not load minishlab/potion-base-8M"]
    assert isinstance(error.value.__cause__, OSError)


def test_empty_offline_cache(tmp_path):
    script = """
from mnv.embeddings import ModelLoadError, get_embedder
try:
    get_embedder("model2vec")
except ModelLoadError as exc:
    print(exc)
else:
    raise AssertionError("Loaded model from an empty cache")
"""
    env = {**os.environ, "HF_HOME": str(tmp_path), "HF_HUB_CACHE": str(tmp_path / "hub"),
           "HUGGINGFACE_HUB_CACHE": str(tmp_path / "hub"), "HF_HUB_OFFLINE": "1"}
    output = subprocess.check_output([sys.executable, "-c", script], text=True, env=env)
    assert output.splitlines() == ["Could not load minishlab/potion-base-8M"]
