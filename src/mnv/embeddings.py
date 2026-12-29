"""Embedding backends for ordered batches of transcript text."""

import os
import sys
from hashlib import sha256

import numpy as np

from mnv.config import RoleConfig
from mnv.diagnostics import Diagnostic
from mnv.index import tokenize
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.providers import ProviderError

DIMENSION = 256
LOCAL_EMBEDDERS = ("hash", "model2vec", "model2vec-multilingual")
STOP_WORDS = frozenset(
    (
        "a", "an", "and", "are", "as", "at", "be", "by", "do", "for", "from", "has",
        "have", "i", "if", "in", "is", "it", "its", "of", "on", "or", "so", "that",
        "the", "then", "this", "to", "was", "we", "were", "what", "when", "with", "you",
    )
)


def _normalize(rows: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(rows, axis=1, keepdims=True)
    return np.divide(rows, norms, out=rows, where=norms != 0)


class HashEmbedder:
    name = "hash-256-v1"
    dimension = DIMENSION

    def embed(self, texts: list[str]) -> np.ndarray:
        rows = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for row, text in zip(rows, texts):
            for token in tokenize(text):
                if token not in STOP_WORDS:
                    digest = sha256(token.encode("utf-8")).digest()
                    position = int.from_bytes(digest[:4], "big") % self.dimension
                    row[position] += 1 if digest[4] & 1 else -1
        return _normalize(rows)

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed([text])[0]


MODEL_ID = "minishlab/potion-base-8M"
REVISION = "bf8b056651a2c21b8d2565580b8569da283cab23"


class ModelLoadError(Exception):
    """A user-facing error loading the pinned model."""


class Model2VecEmbedder:
    model_id = MODEL_ID
    revision = REVISION
    name = f"model2vec:{MODEL_ID}@{REVISION}"
    dimension = DIMENSION

    def __init__(self, *, local_files_only: bool = False, quiet: bool = False):
        try:
            from huggingface_hub import snapshot_download
            from model2vec import StaticModel
            from model2vec.persistence.utils import SilentTqdm

            path = snapshot_download(
                repo_id=self.model_id,
                revision=self.revision,
                local_files_only=local_files_only,
                tqdm_class=SilentTqdm if quiet else None,
                allow_patterns=["config.json", "model.safetensors", "tokenizer.json", "modules.json"],
            )
            self._model = StaticModel.from_pretrained(path, force_download=False)
            if self._model.dim != self.dimension:
                raise ValueError("Unexpected model dimension")
        except Exception as exc:
            raise ModelLoadError(Diagnostic("Could not load " + self.model_id)) from exc

    def embed(self, texts: list[str]) -> np.ndarray:
        rows = np.zeros((len(texts), self.dimension), dtype=np.float32)
        indices = [i for i, text in enumerate(texts) if tokenize(text)]
        if indices:
            rows[indices] = self._model.encode([texts[i] for i in indices])
        return _normalize(rows)

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed([text])[0]


class MultilingualEmbedder(Model2VecEmbedder):
    weights_mb = 512
    model_id = "minishlab/potion-multilingual-128M"
    revision = "73908c3438cf03b6a01bcb9611d62b23d0726f08"
    name = f"model2vec:{model_id}@{revision}"

    def __init__(self, *, local_files_only: bool = True, quiet: bool = False):
        super().__init__(local_files_only=local_files_only, quiet=quiet)

    @classmethod
    def for_new_store(cls):
        from huggingface_hub import try_to_load_from_cache

        if os.getenv("HF_HUB_OFFLINE") == "1":
            return cls(quiet=True)
        if not all(
            isinstance(try_to_load_from_cache(cls.model_id, filename, revision=cls.revision), str)
            for filename in ("config.json", "tokenizer.json", "model.safetensors")
        ):
            if cls.weights_mb > 100:
                print(f"Downloading {cls.model_id} ({cls.weights_mb} MB of weights).",
                      file=sys.stderr, flush=True)
            return cls(local_files_only=False, quiet=True)
        return cls(quiet=True)


def default_embedder(mode: str) -> str:
    return "model2vec-multilingual" if mode == "multilingual" else "model2vec"


def env_embedder() -> str | None:
    """Keep the internal store alias out of the public environment selector."""
    name = os.environ.get("MNV_EMBEDDER")
    if name is not None and name not in ("hash", "model2vec", "openai"):
        raise ValueError(Diagnostic("Unknown embedder: {}", repr(name)))
    return name


def select_embedder(
    name: str | None = None, *, role: RoleConfig | None = None,
) -> tuple[str, type[HashEmbedder] | type[Model2VecEmbedder] | type[OpenAIEmbedder]]:
    """Resolve the requested alias and backend type without loading a model."""
    default = "model2vec" if role is None else role.provider
    selected = name if name is not None else env_embedder() or default
    if selected == "hash":
        return selected, HashEmbedder
    if selected == "model2vec":
        return selected, Model2VecEmbedder
    if selected == "model2vec-multilingual":
        return selected, MultilingualEmbedder
    if selected == "openai":
        if role is None or role.provider != "openai":
            raise ProviderError(Diagnostic("embed configuration: expected an openai role"))
        return selected, OpenAIEmbedder
    raise ValueError(Diagnostic("Unknown embedder: {}", repr(selected)))


def get_embedder(
    name: str | None = None, *, role: RoleConfig | None = None,
    local_files_only: bool = False, quiet: bool = False,
) -> HashEmbedder | Model2VecEmbedder | OpenAIEmbedder:
    _, backend = select_embedder(name, role=role)
    if backend is OpenAIEmbedder:
        assert role is not None
        return backend(role)
    if backend is MultilingualEmbedder:
        return backend(quiet=quiet)
    if backend is Model2VecEmbedder:
        return backend(local_files_only=local_files_only, quiet=quiet)
    return backend()
