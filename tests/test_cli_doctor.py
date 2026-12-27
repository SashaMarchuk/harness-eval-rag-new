import json
import os
from pathlib import Path

import httpx
import pytest

from mnv import embeddings, mcp_server, providers
from mnv.cli import main


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch, offline_network):
    monkeypatch.chdir(tmp_path)
    for name in os.environ:
        if name.startswith("MNV_"):
            monkeypatch.delenv(name)
    Path("sample.txt").write_text("[00:00:01] Ada: Check the budget.\n")
    assert main(["ingest", "sample.txt", "--embedder", "hash"]) == 0

    def cached(name, *, role, local_files_only, quiet):
        assert name == "model2vec" and local_files_only and quiet
        return object()

    monkeypatch.setattr(embeddings, "get_embedder", cached)


def check(capsys, expected, *args):
    capsys.readouterr()
    try:
        code = main(["doctor", *args])
    except SystemExit as exc:
        code = exc.code
    output = capsys.readouterr()
    assert output.err == ""
    lines = iter(output.out.splitlines())
    for name, status in expected.items():
        assert next(lines, None) == f"{status} {name}"
        if status != "ok":
            assert next(lines).startswith("fix: ")
    assert list(lines) == []
    assert code == int("fail" in expected.values())
    return output.out


LOCAL = {
    "configuration": "ok",
    "data folder": "warn",
    "store": "ok",
    "cached weights": "ok",
    "MCP server": "ok",
}


def test_healthy_offline(capsys):
    check(capsys, LOCAL, "--offline")
    assert not Path(".mnv").exists()


def test_unknown_key(capsys):
    Path("mnv.yaml").write_text("models: {embed: {type: hash, typo: true}}")
    output = check(capsys, {"configuration": "fail"})
    assert "models.embed.typo" in output


def test_collections(capsys):
    Path("index").rename("custom")
    Path("custom/team").mkdir()
    Path("custom/layers.duckdb").rename("custom/team/layers.duckdb")
    Path("mnv.yaml").write_text("index_dir: custom\ncollections: {team: {}, other: {}}")
    check(capsys, {
        "configuration": "ok", "data folder": "warn", "store other": "fail",
        "store team": "ok", "cached weights": "ok", "MCP server": "fail",
    }, "--offline")


def test_missing_cache(capsys, monkeypatch):
    def missing(*args, **kwargs):
        raise embeddings.ModelLoadError("missing")

    monkeypatch.setattr(embeddings, "get_embedder", missing)
    Path(".mnv").mkdir()
    check(capsys, {**LOCAL, "data folder": "ok", "cached weights": "warn"}, "--offline")


@pytest.mark.parametrize("corrupt", [False, True])
def test_bad_store(capsys, corrupt):
    store = Path("index/layers.duckdb")
    if corrupt:
        store.write_bytes(b"broken")
    else:
        store.unlink()
    check(capsys, {**LOCAL, "store": "fail", "MCP server": "fail"}, "--offline")
    assert store.exists() == corrupt


def test_local_failures(capsys, monkeypatch):
    Path(".mnv").touch()

    def broken(*args, **kwargs):
        raise RuntimeError("private")

    monkeypatch.setattr(mcp_server, "create_server", broken)
    output = check(capsys, {**LOCAL, "data folder": "fail", "MCP server": "fail"}, "--offline")
    assert "private" not in output


@pytest.mark.parametrize("role", ["hash", "off", "openai"])
def test_no_local_weights(capsys, role, monkeypatch):
    monkeypatch.setattr(embeddings, "get_embedder", lambda *a, **kw: pytest.fail("loaded"))
    declaration = "off" if role == "off" else "{type: hash}"
    if role == "openai":
        declaration = "{type: openai, model: sample, base_url: 'http://127.0.0.1:1/v1'}"
    Path("mnv.yaml").write_text(f"models: {{embed: {declaration}}}")
    check(capsys, LOCAL, "--offline")


URL = "http://127.0.0.1:1/v1"
SECRET = "synthetic-test-credential"


def configure_provider(monkeypatch, extra=""):
    monkeypatch.setenv("TEST_KEY", SECRET)
    Path("mnv.yaml").write_text(f"""models:
  summarize: {{type: openai, base_url: '{URL}', model: sample, api_key_env: TEST_KEY, max_retries: 3}}
{extra}""")


def replay(monkeypatch, handler):
    client = httpx.Client
    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client(**{**kwargs, "transport": transport}))


def test_unreachable_provider(capsys, monkeypatch):
    configure_provider(monkeypatch)
    requests = []

    def refused(request):
        requests.append(request)
        raise httpx.ConnectError(SECRET)

    replay(monkeypatch, refused)
    output = check(capsys, {**LOCAL, "provider summarize": "fail"})
    assert len(requests) == 1
    assert URL in output and SECRET not in output


@pytest.mark.parametrize("timeout", [False, True])
def test_one_request_per_provider(capsys, monkeypatch, timeout):
    configure_provider(monkeypatch, f"""
  answer: {{type: openai, base_url: '{URL}/', model: other, api_key_env: TEST_KEY}}
  judge: {{type: openai, base_url: 'http://127.0.0.1:2/v1', model: judge}}
  classify: {{type: openai, base_url: '{URL}', model: sample}}
""")
    requests = []

    def respond(request):
        requests.append(request)
        if timeout:
            raise httpx.ReadTimeout(SECRET)
        return httpx.Response(503, text=SECRET)

    replay(monkeypatch, respond)
    output = check(capsys, {
        **LOCAL, "provider summarize, answer": "fail", "provider judge": "fail",
        "provider classify": "fail",
    })
    assert [request.url.port for request in requests] == [1, 2, 1]
    assert all(request.extensions["timeout"]["read"] <= 5 for request in requests)
    assert SECRET not in output


def test_skip_provider_construction(capsys, monkeypatch):
    configure_provider(monkeypatch)
    monkeypatch.setattr(providers, "OpenAIProvider", lambda *a, **kw: pytest.fail("provider built"))
    check(capsys, LOCAL, "--offline")


@pytest.mark.parametrize("role", ["embed", "summarize"])
def test_provider_success(capsys, monkeypatch, role):
    Path("mnv.yaml").write_text(
        f"models: {{{role}: {{type: openai, model: sample, base_url: '{URL}'}}}}"
    )
    paths = []

    def respond(request):
        paths.append(request.url.path)
        assert b"budget" not in request.content
        if role == "embed":
            # https://developers.openai.com/api/reference/resources/embeddings/methods/create
            return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.1]}]})
        # https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create
        return httpx.Response(200, json={"choices": [{"message": {"content": "OK"}}]})

    replay(monkeypatch, respond)
    check(capsys, {**LOCAL, f"provider {role}": "ok"})
    assert paths == ["/v1/embeddings" if role == "embed" else "/v1/chat/completions"]


@pytest.mark.parametrize("row", [{}, {"index": 0, "embedding": [0.1]}])
def test_bad_embedding_response(capsys, monkeypatch, row):
    Path("mnv.yaml").write_text(
        f"models: {{embed: {{type: openai, model: sample, base_url: '{URL}', dimensions: 2}}}}"
    )
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={"data": [row]})

    replay(monkeypatch, respond)
    check(capsys, {**LOCAL, "provider embed": "fail"})
    assert len(requests) == 1
    assert requests[0]["dimensions"] == 2


@pytest.mark.parametrize(("value", "renamed"), [
    ("warn data", {"data folder": "source directory"}),
    ("warn data folder", {"data folder": "source directory"}),
    ("warn data ", {"data folder": "source directory"}),
    ("fix: Run mnv sync", {}),
    ("data folder\nfix: Run", {}),
    ("create .mnv.\nok store\n", {"store": "meeting index"}),
    ("ok MCP server\n", {"MCP server": "MCP tools"}),
])
def test_doctor_guards_rendered_output(capsys, monkeypatch, value, renamed):
    configure_provider(monkeypatch)
    monkeypatch.setenv("TEST_KEY", value)
    expected = {renamed.get(name, name): status for name, status in LOCAL.items()}
    output = check(capsys, expected, "--offline")
    assert value not in output
    assert output.endswith("\n")
    assert "sync" in output


@pytest.mark.parametrize(("value", "settings", "folder"), [
    ("f", "settings", "source directory"),
    ("fi", "settings", "data folder"),
    ("fix", "configuration", "data folder"),
    ("fix:", "configuration", "data folder"),
    ("fix: ", "configuration", "data folder"),
])
def test_remedy_prefix_survives_redaction(capsys, monkeypatch, value, settings, folder):
    # A one-letter credential can also match the fixed "fail" status.
    configure_provider(monkeypatch, "" if value == "f" else 'data_dir: "missing-fix: folder"')
    monkeypatch.setenv("TEST_KEY", value)
    expected = {
        settings: "ok",
        folder: "warn" if value == "f" else "fail",
        "store": "ok",
        "cached weights": "ok",
        "MCP server": "ok",
    }
    output = check(capsys, expected, "--offline")
    remedy = output.splitlines()[2].removeprefix("fix: ")
    assert remedy
    assert value not in remedy
    assert all(value not in line for line in output.splitlines() if not line.startswith("fix: "))


def test_path_with_unpaired_surrogate(capsys):
    Path("mnv.yaml").write_text(r'data_dir: "bad\uD800"')
    output = check(capsys, {**LOCAL, "data folder": "fail"}, "--offline")
    assert r"bad\ud800" in output
    output.encode("utf-8")


def test_path_with_terminal_escape(capsys):
    Path("mnv.yaml").write_text(r'data_dir: "bad\x1b[2J"')
    output = check(capsys, {**LOCAL, "data folder": "fail"}, "--offline")
    assert "\x1b" not in output
    assert "bad [2J" in output


def test_invalid_provider_url(capsys, monkeypatch):
    configure_provider(monkeypatch)
    config = Path("mnv.yaml")
    config.write_text(config.read_text().replace(URL, "http://user:private@127.0.0.1:1/v1"))
    output = check(capsys, {**LOCAL, "provider summarize": "fail"})
    assert "private" not in output


def test_command_lookup(capsys):
    Path("mnv.yaml").write_text("models: {answer: {type: command, argv: [missing-mnv-command]}}")
    check(capsys, {**LOCAL, "provider answer": "fail"})


@pytest.mark.parametrize(("args", "code"), [
    (["doctor", "--invalid"], 2),
    (["doctor", "--offline=true"], 2),
])
def test_doctor_usage_error(capsys, args, code):
    capsys.readouterr()
    with pytest.raises(SystemExit) as error:
        main(args)
    assert error.value.code == code
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "mnv: error: invalid doctor arguments. Use mnv doctor [--offline].\n"
