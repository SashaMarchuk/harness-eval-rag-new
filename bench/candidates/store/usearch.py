from candidates.store.common import NativeAdapter

PACKAGES = {"usearch": "usearch", "numkong": "numkong"}


class Adapter(NativeAdapter):
    def build_index(self, path, vectors):
        import numpy as np
        from usearch.index import Index

        self.index = Index(ndim=vectors.shape[1], metric="ip", dtype="f32")
        self.index.add(np.arange(len(vectors)), vectors)
        self.index.save(str(path / "windows.usearch"))

    def scores(self, query):
        matches = self.index.search(query, len(self.keys), exact=True)
        return zip(matches.keys, 1.0 - matches.distances, strict=True)
