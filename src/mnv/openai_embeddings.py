"""Embedding backend for an OpenAI-compatible provider."""

import numpy as np

from mnv.config import RoleConfig
from mnv.providers import OpenAIProvider


class OpenAIEmbedder:
    def __init__(self, role: RoleConfig):
        self._provider = OpenAIProvider("embed", role)
        self._dimensions = role.options.get("dimensions")
        self._document_prefix = role.options.get("document_prefix", "")
        self._query_prefix = role.options.get("query_prefix", "")
        try:
            probe = self._request(["dimension probe"], self._dimensions)
        except BaseException:
            self.close()
            raise
        self.dimension = probe.shape[1]
        self.name = f"openai:{self._provider.model}:{self.dimension}"

    def close(self) -> None:
        self._provider.close()

    def embed(self, texts: list[str]) -> np.ndarray:
        return self._embed(texts, self._document_prefix)

    def embed_query(self, text: str) -> np.ndarray:
        return self._embed([text], self._query_prefix)[0]

    def _embed(self, texts: list[str], prefix: str) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)
        return self._request([prefix + text for text in texts], self.dimension)

    def _request(self, texts: list[str], dimension: int | None) -> np.ndarray:
        payload = {"encoding_format": "float", "input": texts}
        if self._dimensions is not None:
            payload["dimensions"] = self._dimensions
        data = self._provider.post("embeddings", payload).get("data")
        if not isinstance(data, list) or len(data) != len(texts):
            raise self._provider.error("embeddings", "invalid response row count")
        ordered: list[np.ndarray | None] = [None] * len(texts)
        for item in data:
            if not isinstance(item, dict):
                raise self._provider.error("embeddings", "invalid response row")
            index = item.get("index")
            if type(index) is not int or not 0 <= index < len(ordered) or ordered[index] is not None:
                raise self._provider.error("embeddings", "invalid response row index")
            values = item.get("embedding")
            if not isinstance(values, list) or not values or (
                dimension is not None and len(values) != dimension
            ):
                raise self._provider.error("embeddings", "invalid vector dimension")
            ordered[index] = self._normalize(values)
        return np.stack(ordered)

    def _normalize(self, values: list) -> np.ndarray:
        if any(type(value) not in (float, int) for value in values):
            raise self._provider.error("embeddings", "invalid vector values")
        try:
            wide = np.asarray(values, dtype=np.float64)
        except OverflowError:
            wide = None
        if wide is None or not np.isfinite(wide).all():
            raise self._provider.error("embeddings", "nonfinite vector values")
        with np.errstate(over="ignore", under="ignore"):
            row = wide.astype(np.float32)
        if not np.isfinite(row).all():
            raise self._provider.error("embeddings", "nonfinite float32 vector values")
        norm = np.linalg.norm(row.astype(np.float64))
        if norm == 0:
            raise self._provider.error("embeddings", "zero vector")
        return (row / norm).astype(np.float32)
