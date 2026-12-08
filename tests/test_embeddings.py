import os
import subprocess
import sys

import numpy as np

from mnv.embeddings import HashEmbedder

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
