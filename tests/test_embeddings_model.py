import numpy as np
import pytest

from mnv.embeddings import get_embedder


@pytest.mark.model
def test_real_model_ranks_paraphrase():
    backend = get_embedder("model2vec", local_files_only=True)
    rows = backend.embed(["customers were charged twice", "billing bug refund", "hiring a designer"])
    assert rows.shape == (3, 256)
    assert rows.dtype == np.float32
    np.testing.assert_allclose(np.linalg.norm(rows, axis=1), 1, atol=1e-6)
    assert rows[0] @ rows[1] > rows[0] @ rows[2]
