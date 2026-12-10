"""Embedding backend for an OpenAI-compatible provider."""

from fractions import Fraction
from threading import Lock

import numpy as np

from mnv.config import RoleConfig, provider_fields
from mnv.providers import OpenAIProvider


class OpenAIEmbedder:
    def __init__(self, role: RoleConfig):
        self._provider = OpenAIProvider("embed", role)
        self._dimensions = role.options.get("dimensions")
        self._document_prefix = role.options.get("document_prefix", "")
        self._query_prefix = role.options.get("query_prefix", "")
        fields = provider_fields("embed", "openai")
        self._batch_size = role.options.get("batch_size", fields["batch_size"].default)
        self._max_input_chars = role.options.get(
            "max_input_chars", fields["max_input_chars"].default
        )
        self._cut_count = 0
        self._cut_lock = Lock()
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

    @property
    def cut_count(self) -> int:
        """Number of inputs truncated over the lifetime of this backend."""
        with self._cut_lock:
            return self._cut_count

    def _embed(self, texts: list[str], prefix: str) -> np.ndarray:
        rows = np.zeros((len(texts), self.dimension), dtype=np.float32)
        indices = [index for index, text in enumerate(texts) if text.strip()]
        limit = self._max_input_chars
        for start in range(0, len(indices), self._batch_size):
            batch = indices[start:start + self._batch_size]
            submitted = []
            inputs = []
            cuts = 0
            for index in batch:
                text = prefix + texts[index]
                if len(text) > limit:
                    end = limit
                    if not text[limit].isspace():
                        while end and not text[end - 1].isspace():
                            end -= 1
                    text = text[:end].rstrip()
                    cuts += 1
                if text:
                    submitted.append(index)
                    inputs.append(text)
            with self._cut_lock:
                self._cut_count += cuts
            if inputs:
                rows[submitted] = self._request(inputs, self.dimension)
        return rows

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
            # JSON integers can exceed float64 even when their direction is representable.
            if any(isinstance(v, float) and not np.isfinite(v) for v in values):
                raise self._provider.error("embeddings", "nonfinite vector values") from None
            largest = max(map(abs, values))
            wide = np.array([float(Fraction(v) / largest) for v in values])
        if not np.isfinite(wide).all():
            raise self._provider.error("embeddings", "nonfinite vector values")
        scale = np.max(np.abs(wide))
        if scale == 0:
            raise self._provider.error("embeddings", "zero vector")
        wide /= scale
        return (wide / np.linalg.norm(wide)).astype(np.float32)
