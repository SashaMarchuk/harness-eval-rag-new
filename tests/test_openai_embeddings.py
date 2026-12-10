import httpx
import numpy as np
import pytest

from mnv.config import RoleConfig
from mnv.embeddings import get_embedder


def _role(*, hosted=False, **options):
    return RoleConfig("openai", {
        "base_url": "https://embed.example.test/api/v1/" if hosted else "http://127.0.0.1:11434/v1",
        "model": "fake-embed:small",
        **options,
    })


def _vectors(*vectors):
    return httpx.Response(200, json={"data": [
        {"index": index, "embedding": vector} for index, vector in enumerate(vectors)
    ]})


def _use_transport(monkeypatch, fake):
    client = httpx.Client

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)


@pytest.mark.parametrize("hosted", [False, True], ids=["local", "hosted"])
def test_probe_and_embed_through_factory(openai_transport, monkeypatch, hosted):
    key_option = {"api_key_env": "TEST_EMBED_KEY"} if hosted else {}
    if hosted:
        monkeypatch.setenv("TEST_EMBED_KEY", "synthetic-embedding-test-key")

    def reply(request):
        if hosted:
            assert request.headers["Authorization"] == "Bearer synthetic-embedding-test-key"
        return _vectors([3, 4, 0])

    fake = openai_transport(reply, reply, reply)
    closed = []
    monkeypatch.setattr(fake.transport, "close", lambda: closed.append(True))
    _use_transport(monkeypatch, fake)
    role = _role(hosted=hosted, document_prefix="passage: ", query_prefix="query: ", **key_option)
    backend = get_embedder("openai", role=role, local_files_only=True, quiet=True)
    try:
        assert backend.name == "openai:fake-embed:small:3"
        assert backend.dimension == 3
        docs = backend.embed(["hello"])
        query = backend.embed_query("hi")
    finally:
        backend.close()
    assert closed == [True]
    assert docs.shape == (1, 3)
    assert query.shape == (3,)
    assert docs.dtype == query.dtype == np.float32
    np.testing.assert_allclose(docs, [[0.6, 0.8, 0]])
    np.testing.assert_allclose(query, [0.6, 0.8, 0])
    assert [request["body"] for request in fake.requests] == [
        {"model": "fake-embed:small", "encoding_format": "float", "input": [value]}
        for value in ("dimension probe", "passage: hello", "query: hi")
    ]
    assert [request["path"] for request in fake.requests] == [
        "/api/v1/embeddings" if hosted else "/v1/embeddings"
    ] * 3
    assert [request["method"] for request in fake.requests] == ["POST"] * 3
    assert [request["authorized"] for request in fake.requests] == [hosted] * 3


def test_local_query_matches_one_document():
    backend = get_embedder("hash")
    np.testing.assert_array_equal(backend.embed_query("hello"), backend.embed(["hello"])[0])
