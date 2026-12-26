from candidates.store.common import NativeAdapter

PACKAGES = {
    "lancedb": "lancedb",
    "pyarrow": "pyarrow",
    "lance_namespace": "lance-namespace",
    "lance_namespace_urllib3_client": "lance-namespace-urllib3-client",
    "urllib3": "urllib3",
    "tzdata": "tzdata",
    "deprecation": "deprecation",
    "dateutil": "python-dateutil",
}


class Adapter(NativeAdapter):
    def build_index(self, path, vectors):
        import lancedb
        import pyarrow as pa

        data = pa.table({
            "key": range(len(vectors)),
            "vector": pa.FixedSizeListArray.from_arrays(vectors.ravel(), vectors.shape[1]),
        })
        self.table = lancedb.connect(str(path / "lance")).create_table("windows", data)

    def scores(self, query):
        results = (
            self.table.search(query).distance_type("dot").limit(len(self.keys))
            .select(["key", "_distance"]).to_arrow()
        )
        return zip(results["key"].to_pylist(), 1.0 - results["_distance"].to_numpy(), strict=True)
