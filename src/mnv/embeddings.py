"""Local embedding backends for ordered batches of transcript text."""

from hashlib import sha256

import numpy as np

from mnv.index import tokenize

DIMENSION = 256
STOP_WORDS = frozenset(
    "a an and are as at be by do for from has have i if in is it its of on or so "
    "that the then this to was we were what when with you".split()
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
