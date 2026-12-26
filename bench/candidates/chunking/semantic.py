import numpy as np
from candidates.chunking.common import Alternative

from mnv.embeddings import get_embedder
from mnv.windows import token_count

PACKAGES = {
    "chonkie": "chonkie==1.7.0",
    "chonkie_core": "chonkie-core==0.10.2",
    "tokie": "tokie==0.3.0",
    "tenacity": "tenacity==9.2.1",
}


class Adapter(Alternative):
    def ends(self, text, budget):
        from chonkie import SemanticChunker
        from chonkie.embeddings.base import BaseEmbeddings

        if not hasattr(self, "embedder"):
            self.embedder = get_embedder(local_files_only=True, quiet=True)
        backend = self.embedder

        class Local(BaseEmbeddings):
            @property
            def dimension(self):
                return backend.dimension

            def get_tokenizer(self):
                return token_count

            def embed(self, text):
                return backend.embed([text])[0]

            def embed_batch(self, texts):
                return backend.embed(texts)

            def similarity(self, u, v):
                # The local embedder returns unit vectors or zeros.
                return np.dot(u, v)

        chunker = SemanticChunker(
            embedding_model=Local(),
            chunk_size=budget,
            threshold=0.8,
            similarity_window=3,
            min_characters_per_sentence=1,
            delim=[". ", "! ", "? ", "\n", "。", "！", "？"],
        )
        return [chunk.end_index for chunk in chunker.chunk(text)]
