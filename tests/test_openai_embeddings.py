import json

import httpx
import numpy as np
import pytest

from mnv.config import RoleConfig
from mnv.embeddings import get_embedder
from mnv.providers import ProviderError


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


def test_default_batch_sizes_and_dimension(openai_transport, monkeypatch):
    def reply(request):
        vectors = []
        for text in json.loads(request.content)["input"]:
            row = [0] * 1024
            row[int(text)] = 7
            vectors.append(row)
        return _vectors(*vectors)

    fake = openai_transport(_vectors([7] * 1024), reply, reply, reply)
    _use_transport(monkeypatch, fake)
    monkeypatch.delenv("MNV_EMBEDDER")
    backend = get_embedder(role=_role())
    try:
        inputs = [str(index) for index in range(70)]
        rows = backend.embed(inputs)
        bodies = [request["body"] for request in fake.requests]
        assert [len(body["input"]) for body in bodies] == [1, 32, 32, 6]
        assert [text for body in bodies[1:] for text in body["input"]] == inputs
        assert all(body["encoding_format"] == "float" and "dimensions" not in body for body in bodies)
        assert rows.shape == (70, 1024)
        assert rows.dtype == np.float32
        np.testing.assert_array_equal(rows, np.eye(70, 1024, dtype=np.float32))
    finally:
        backend.close()


def test_reorders_batches_and_restores_blanks(openai_transport, monkeypatch):
    reordered = httpx.Response(200, json={"data": [
        {"index": 1, "embedding": [0, 1e-35, 0]},
        {"index": 0, "embedding": [3e38, 0, 0]},
    ]})
    fake = openai_transport(_vectors([1, 1, 1]), reordered, _vectors([0, 0, -3]))
    _use_transport(monkeypatch, fake)
    backend = get_embedder(
        "openai", role=_role(batch_size=2, dimensions=3, document_prefix="passage: ")
    )
    try:
        rows = backend.embed(["", "first", " \t\n", "second", "third", ""])
        np.testing.assert_array_equal(rows, [
            [0, 0, 0], [1, 0, 0], [0, 0, 0], [0, 1, 0], [0, 0, -1], [0, 0, 0],
        ])
        assert backend.embed([]).shape == (0, 3)
        np.testing.assert_array_equal(backend.embed_query(" "), [0, 0, 0])
        assert backend.cut_count == 0
    finally:
        backend.close()
    bodies = [request["body"] for request in fake.requests]
    assert [body["input"] for body in bodies] == [
        ["dimension probe"], ["passage: first", "passage: second"], ["passage: third"],
    ]
    assert all(body["dimensions"] == 3 for body in bodies)


def test_default_word_limit(openai_transport, monkeypatch):
    fake = openai_transport(*[_vectors([1, 2, 3]) for _ in range(2)])
    _use_transport(monkeypatch, fake)
    backend = get_embedder("openai", role=_role())
    try:
        backend.embed(["word " * 1000])
        assert backend.cut_count == 1
    finally:
        backend.close()
    sent = fake.requests[1]["body"]["input"][0]
    assert sent == ("word " * 800).rstrip()
    assert len(sent) <= 4000


def test_final_budget_and_cut_count_with_retry(openai_transport, monkeypatch):
    fake = openai_transport(
        _vectors([1, 2, 3]), httpx.Response(429, headers={"Retry-After": "0"}),
        _vectors([1, 2, 3], [1, 2, 3], [1, 2, 3]), _vectors([1, 2, 3]),
    )
    _use_transport(monkeypatch, fake)
    backend = get_embedder(
        "openai", role=_role(max_input_chars=14, document_prefix="passage: ", query_prefix="query: ")
    )
    try:
        backend.embed(["extraordinary", "abcd efg", "abcde"])
        assert backend.cut_count == 2
        backend.embed_query("abcdefghijklmnop")
        assert backend.cut_count == 3
    finally:
        backend.close()
    document_inputs = ["passage:", "passage: abcd", "passage: abcde"]
    assert [request["body"]["input"] for request in fake.requests] == [
        ["dimension probe"], document_inputs, document_inputs, ["query:"],
    ]


def test_no_complete_word_fits(openai_transport, monkeypatch):
    fake = openai_transport(_vectors([1, 2, 3]), _vectors([1, 2, 3]))
    _use_transport(monkeypatch, fake)
    backend = get_embedder("openai", role=_role(max_input_chars=4))
    try:
        np.testing.assert_array_equal(backend.embed_query("singlelongword"), np.zeros(3))
        assert backend.cut_count == 1
        mixed = backend.embed(["toolong", "ok", "alsotoolong"])
        np.testing.assert_array_equal(mixed[[0, 2]], np.zeros((2, 3)))
        np.testing.assert_allclose(mixed[1], [1, 2, 3] / np.sqrt(14))
        assert backend.cut_count == 3
    finally:
        backend.close()
    assert [entry["body"]["input"] for entry in fake.requests] == [["dimension probe"], ["ok"]]


@pytest.mark.parametrize(("vector", "dimensions", "detail"), [
    ([], None, "invalid vector dimension"),
    ([1, 1], 3, "invalid vector dimension"),
    ([0, 0], None, "zero vector"),
])
def test_invalid_probe_closes_transport(openai_transport, monkeypatch, vector, dimensions, detail):
    fake = openai_transport(_vectors(vector))
    _use_transport(monkeypatch, fake)
    closed = []
    monkeypatch.setattr(fake.transport, "close", lambda: closed.append(True))
    role = _role() if dimensions is None else _role(dimensions=dimensions)
    with pytest.raises(ProviderError, match=f"embed embeddings: {detail}"):
        get_embedder("openai", role=role)
    assert len(fake.requests) == 1
    assert closed == [True]


@pytest.mark.parametrize(("data", "detail"), [
    ([], "invalid response row count"),
    ([{"index": 0, "embedding": [1, 2]}, {"index": 0, "embedding": [1, 2]}],
     "invalid response row index"),
    ([{"index": 1, "embedding": [1, 2]}, {"embedding": [1, 2]}], "invalid response row index"),
    ([{"index": 0, "embedding": [1, 2]}, {"index": 2, "embedding": [1, 2]}],
     "invalid response row index"),
    ([{"index": False, "embedding": [1, 2]}, {"index": 1, "embedding": [1, 2]}],
     "invalid response row index"),
    ([{"index": 0, "embedding": [1]}, {"index": 1, "embedding": [1, 2]}],
     "invalid vector dimension"),
])
def test_invalid_response_structure(openai_transport, monkeypatch, data, detail):
    fake = openai_transport(_vectors([1, 2]), httpx.Response(200, json={"data": data}))
    _use_transport(monkeypatch, fake)
    backend = get_embedder("openai", role=_role())
    try:
        with pytest.raises(ProviderError, match=f"embed embeddings: {detail}"):
            backend.embed(["one", "two"])
    finally:
        backend.close()


@pytest.mark.parametrize(("vector", "detail"), [
    (["untrusted value", 2], "invalid vector values"),
    ([True, 2], "invalid vector values"),
    ([float("nan"), 2], "nonfinite vector values"),
    ([float("inf"), 2], "nonfinite vector values"),
    ([0, 0], "zero vector"),
])
def test_invalid_response_values(openai_transport, monkeypatch, vector, detail):
    body = json.dumps({"data": [{"index": 0, "embedding": vector}]})
    fake = openai_transport(_vectors([1, 2]), httpx.Response(200, content=body))
    _use_transport(monkeypatch, fake)
    backend = get_embedder("openai", role=_role())
    try:
        with pytest.raises(ProviderError, match=f"^embed embeddings: {detail}$"):
            backend.embed(["one"])
    finally:
        backend.close()


@pytest.mark.parametrize("scale", [1e-100, 1e-46, 1e-45, 1e39, 8e307, 5e-324, 10**400])
def test_finite_vector_retains_direction(openai_transport, monkeypatch, scale):
    vector = [scale, -2 * scale] + [0] * 1022
    fake = openai_transport(_vectors(vector), _vectors(vector))
    _use_transport(monkeypatch, fake)
    backend = get_embedder("openai", role=_role())
    try:
        row = backend.embed_query("billing")
        assert row.dtype == np.float32
        np.testing.assert_allclose(row, np.array([1, -2] + [0] * 1022) / np.sqrt(5))
    finally:
        backend.close()


@pytest.mark.parametrize(("vector", "expected"), [
    ([1e39, 2], [1, 2e-39]),
    ([1e-100, 0], [1, 0]),
    ([10**400, 2], [1, 0]),
])
def test_finite_vector_with_dominant_component(openai_transport, monkeypatch, vector, expected):
    fake = openai_transport(_vectors(vector), _vectors(vector))
    _use_transport(monkeypatch, fake)
    backend = get_embedder("openai", role=_role())
    try:
        np.testing.assert_array_equal(backend.embed_query("budget"), np.float32(expected))
    finally:
        backend.close()


@pytest.mark.parametrize("exponent", [-400, 400, -324])
def test_wire_exponent_preserves_embedding_direction(openai_transport, monkeypatch, exponent):
    body = f'{{"data":[{{"index":0,"embedding":[3e{exponent},-4e{exponent}]}}]}}'
    fake = openai_transport(_vectors([1, 0]), httpx.Response(200, content=body))
    _use_transport(monkeypatch, fake)
    backend = get_embedder("openai", role=_role())
    try:
        np.testing.assert_allclose(backend.embed_query("billing"), [0.6, -0.8])
    finally:
        backend.close()


def test_long_integer_and_exponent_vectors_match(openai_transport, monkeypatch):
    zeros = "0" * 4300
    encodings = [f"3{zeros},-4{zeros}", "3e4300,-4e4300"]
    responses = [
        httpx.Response(200, content=f'{{"data":[{{"index":0,"embedding":[{values}]}}]}}')
        for values in encodings
    ]
    fake = openai_transport(_vectors([1, 0]), *responses)
    _use_transport(monkeypatch, fake)
    backend = get_embedder("openai", role=_role())
    try:
        integer_row = backend.embed_query("billing")
        exponent_row = backend.embed_query("billing")
        for row in (integer_row, exponent_row):
            assert row.dtype == np.float32
            np.testing.assert_allclose(row, [0.6, -0.8])
            assert np.linalg.norm(row) == pytest.approx(1.0)
        np.testing.assert_array_equal(integer_row, exponent_row)
    finally:
        backend.close()
