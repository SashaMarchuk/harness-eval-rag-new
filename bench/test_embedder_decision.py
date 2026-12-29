from types import SimpleNamespace

from candidates.embeddings import static


def test_encoder_reused_across_build_and_queries(monkeypatch):
    loads = []
    calls = []

    def load(model, revision):
        loads.append((model, revision))
        return SimpleNamespace(name=model)

    monkeypatch.setattr(static, "Encoder", load)
    monkeypatch.setattr(static.Current, "build", lambda *args: calls.append(static.store.get_embedder()))
    monkeypatch.setattr(static.Current, "query", lambda *args: calls.append(static.semantic.get_embedder()))
    for model in ("first", "second"):
        adapter = static.StaticAdapter()
        adapter.model = model
        adapter.revision = "pinned"
        adapter.build(None, None)
        adapter.query("one")
        adapter.query("two")
        assert all(encoder is adapter.encoder for encoder in calls[-3:])
    assert loads == [("first", "pinned"), ("second", "pinned")]
    assert calls[0] is not calls[3]
