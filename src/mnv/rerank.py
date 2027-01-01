"""Score English passage pairs with the pinned CPU cross-encoder."""

from functools import lru_cache
from math import isfinite

import numpy as np

from mnv.extras import install_command
from mnv.providers import ProviderError

MODEL_ID = "cross-encoder/ms-marco-MiniLM-L6-v2"
REVISION = "233902d25c440f23af6f7d6e94d2946bac0bee0a"


class RerankError(ProviderError):
    """A reranking failure with its own recovery instructions."""


@lru_cache(maxsize=1)
def _load():
    try:
        import onnxruntime
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer
    except ImportError:
        raise RerankError(
            f"local reranking requires the rerank extra. Run {install_command('rerank')}"
        ) from None

    tokenizer = Tokenizer.from_file(hf_hub_download(MODEL_ID, "tokenizer.json", revision=REVISION))
    tokenizer.enable_truncation(max_length=512)
    tokenizer.enable_padding()
    model = hf_hub_download(MODEL_ID, "onnx/model.onnx", revision=REVISION)
    session = onnxruntime.InferenceSession(model, providers=["CPUExecutionProvider"])
    return tokenizer, session


def score(question: str, passages: list[str]) -> list[float]:
    if not passages:
        return []
    try:
        tokenizer, session = _load()
        pairs = tokenizer.encode_batch([(question, passage) for passage in passages])
        inputs = {
            "input_ids": np.asarray([pair.ids for pair in pairs], dtype=np.int64),
            "attention_mask": np.asarray([pair.attention_mask for pair in pairs], dtype=np.int64),
            "token_type_ids": np.asarray([pair.type_ids for pair in pairs], dtype=np.int64),
        }
        scores = session.run(["logits"], inputs)[0].reshape(-1).tolist()
    except ProviderError:
        raise
    # Tokenizers and ONNX Runtime can raise direct subclasses of Exception.
    except Exception:  # noqa: BLE001
        raise RerankError("local reranking failed. Check the model cache and network") from None
    if len(scores) != len(passages) or not all(map(isfinite, scores)):
        raise RerankError("invalid local reranking scores. Check the model cache")
    return scores
