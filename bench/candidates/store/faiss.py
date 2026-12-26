from candidates.store.common import NativeAdapter

PACKAGES = {"faiss": "faiss-cpu"}


class Adapter(NativeAdapter):
    def build_index(self, path, vectors):
        import faiss

        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)
        faiss.write_index(self.index, str(path / "windows.faiss"))

    def scores(self, query):
        scores, keys = self.index.search(query[None, :], len(self.keys))
        return zip(keys[0], scores[0], strict=True)
