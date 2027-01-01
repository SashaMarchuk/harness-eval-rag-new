import io
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import duckdb
import httpx
import pytest

from mnv import doctor, embeddings, local_translation, mcp_server, providers
from mnv.cli import main
from mnv.config import load_config


@pytest.fixture
def closed_url():
    # Reserve a loopback port without listening before the offline guard starts.
    with socket.socket() as port:
        port.bind(("127.0.0.1", 0))
        yield f"http://127.0.0.1:{port.getsockname()[1]}/v1"


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch, request):
    if "closed_url" in request.fixturenames:
        request.getfixturevalue("closed_url")
    else:
        request.getfixturevalue("offline_network")
    monkeypatch.chdir(tmp_path)
    for name in os.environ:
        if name.startswith("MNV_") and name != "MNV_HOME":
            monkeypatch.delenv(name)
    Path("sample.txt").write_text("[00:00:01] Ada: Check the budget.\n")
    assert main(["ingest", "sample.txt", "--embedder", "hash", "--store", "index"]) == 0

    def cached(name, *, role, local_files_only, quiet):
        assert name in {"model2vec", "model2vec-multilingual"}
        assert local_files_only and quiet
        return object()

    monkeypatch.setattr(embeddings, "get_embedder", cached)
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: pytest.fail("loaded translator"))


MISSING_TRANSLATE = "warn translate package missing"
TRANSLATE_FIX = "fix: Only needed for meetings and questions in other languages. Run uv sync --extra translate"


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
        detail = ""
        if name == "cached weights" and load_config().models["embed"].provider == "model2vec" and (
            not load_config().uses_default_embedder or expected.get("store") == "fail"
        ):
            detail = " minishlab/potion-base-8M"
        assert next(lines, None) == f"{status} {name}{detail}"
        if status != "ok":
            assert next(lines).startswith("fix: ")
        if name == "store":
            assert next(lines) in ("ok language.mode english (default)", "ok language.mode <redacted>")
            assert next(lines) == "ok translate package installed"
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


@pytest.mark.parametrize(("encoding", "folder", "expected"), [
    ("utf-8", "café", "café"),
    ("ascii", "café", r"caf\xe9"),
    ("latin-1", "café東京", r"café\u6771\u4eac"),
])
def test_missing_folder_terminal_encoding(tmp_path, encoding, folder, expected):
    Path("mnv.yaml").write_text(f"data_dir: {folder}\n", encoding="utf-8")
    result = subprocess.run(
        [Path(sys.executable).with_name("mnv"), "doctor", "--offline"],
        env={**os.environ, "PYTHONIOENCODING": encoding, "HF_HOME": str(tmp_path / "empty"),
             "MNV_EMBEDDER": "model2vec"},
        capture_output=True,
        check=False,
    )
    assert result.returncode == 1
    assert result.stderr == b""
    lines = result.stdout.decode(encoding).splitlines()
    assert lines[5] in ("ok translate package installed", MISSING_TRANSLATE)
    assert lines == [
        "ok configuration",
        "fail data folder",
        f"fix: Set data_dir to a readable directory or repair {expected}.",
        "ok store",
        "ok language.mode english (default)",
        lines[5],
        *([TRANSLATE_FIX] if lines[5] == MISSING_TRANSLATE else []),
        "warn cached weights minishlab/potion-base-8M",
        "fix: Run mnv ingest online to cache model2vec.",
        "ok MCP server",
    ]


@pytest.mark.parametrize("command", [("config", "check"), ("find", "budget")])
def test_other_command_usage_formats_tab(capsys, command):
    capsys.readouterr()
    with pytest.raises(SystemExit) as exc:
        main([*command, "bad\targ"])
    assert exc.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == f"mnv: error: unrecognized arguments: bad arg. Check mnv {command[0]} --help.\n"


def test_mask_after_terminal_encoding(monkeypatch):
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(io.BytesIO(), encoding="ascii"))
    assert doctor.diagnostic("café-test", {r"caf\xe9-test"}) == "<redacted>"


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
        "language.mode other english (default)": "ok",
        "store team": "ok", "language.mode team english (default)": "ok",
        "translate package installed": "ok", "cached weights": "ok", "MCP server": "fail",
    }, "--offline")


@pytest.mark.parametrize("installed", [True, False])
def test_doctor_language_status(monkeypatch, capsys, installed):
    if not installed:
        def missing():
            raise providers.ProviderError("missing")

        monkeypatch.setattr(local_translation, "check_runtime", missing)
    with duckdb.connect("index/layers.duckdb") as conn:
        conn.execute("DELETE FROM store_info WHERE key = 'language.mode'")
    Path("mnv.yaml").write_text("models: {embed: {type: hash}}\n")

    def status(*, english, exit_code=0):
        capsys.readouterr()
        assert main(["doctor", "--offline"]) == exit_code
        lines = capsys.readouterr().out.splitlines()
        package = "ok translate package installed" if installed else MISSING_TRANSLATE
        assert [line for line in lines if "translate package" in line] == ([package] if english else [])
        assert (TRANSLATE_FIX in lines) == (english and not installed)
        return [line for line in lines if line.startswith("ok language.mode ")]

    assert status(english=False) == ["ok language.mode multilingual (store)"]
    with Path("mnv.yaml").open("a") as config:
        config.write("language: {mode: multilingual}\n")
    assert status(english=False) == ["ok language.mode multilingual (set)"]
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "english")
    assert status(english=True, exit_code=1) == ["ok language.mode english (set)"]
    monkeypatch.delenv("MNV_LANGUAGE__MODE")
    Path("mnv.yaml").write_text("collections: {legacy: {}, fresh: {}}\n")
    Path("index/legacy").mkdir()
    Path("index/layers.duckdb").rename("index/legacy/layers.duckdb")
    assert main(["ingest", "sample.txt", "--store", "index/fresh", "--embedder", "hash"]) == 0
    assert status(english=True) == [
        "ok language.mode fresh english (default)",
        "ok language.mode legacy multilingual (store)",
    ]


def test_missing_cache(capsys, monkeypatch):
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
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


def configure_provider(monkeypatch, extra="", *, url=URL):
    monkeypatch.setenv("TEST_KEY", SECRET)
    Path("mnv.yaml").write_text(f"""models:
  summarize: {{type: openai, base_url: '{url}', model: sample, api_key_env: TEST_KEY, max_retries: 3}}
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


def test_masked_path_preserves_unicode_host(capsys, monkeypatch):
    configure_provider(monkeypatch, url="http://café.local:8080/v1/test")
    monkeypatch.setenv("TEST_KEY", "test")
    replay(monkeypatch, lambda request: httpx.Response(503))
    output = check(capsys, {**LOCAL, "provider summarize": "fail"})
    assert "http://xn--caf-dma.local:8080/v1/<redacted>" in output
    assert_variable_output_safe(output, "test")


@pytest.mark.parametrize("encoding", ["utf-8", "ascii"])
def test_provider_line_separator(monkeypatch, closed_url, encoding):
    Path("mnv.yaml").write_text(
        f'models: {{summarize: {{type: openai, model: sample, '
        rf'base_url: "{closed_url}/a\u2028b"}}}}'
    )
    with io.TextIOWrapper(io.BytesIO(), encoding=encoding, errors="strict") as stream:
        with monkeypatch.context() as patch:
            patch.setattr("sys.stdout", stream)
            assert main(["doctor"]) == 1
        stream.flush()
        lines = stream.buffer.getvalue().decode(encoding).splitlines()
    assert lines[-2:] == [
        "fail provider summarize",
        f"fix: Check the endpoint {closed_url}/a%E2%80%A8b, model and API key.",
    ]


def assert_variable_output_safe(output, value):
    # check() already verifies the exact status and name of every check.
    variable = []
    for line in output.splitlines():
        if line.startswith("fix: "):
            variable.append(line[len("fix: "):])
    assert value not in "\n".join(variable)


@pytest.mark.parametrize("value", ["f", "fail "])
def test_status_collision(capsys, monkeypatch, closed_url, value):
    configure_provider(monkeypatch, url=closed_url)
    monkeypatch.setenv("TEST_KEY", value)
    output = check(capsys, {**LOCAL, "provider summarize": "fail"})
    assert output.endswith(
        f"fail provider summarize\nfix: Check the endpoint {closed_url}, model and API key.\n"
    )
    assert_variable_output_safe(output, value)


def test_status_collision_configuration_failure(capsys):
    capsys.readouterr()
    assert doctor.configuration_failure("file", {"f"}) == 1
    output = capsys.readouterr()
    assert output.err == ""
    assert output.out.startswith("fail configuration\nfix: ")
    assert_variable_output_safe(output.out, "f")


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


def test_credential_equal_to_two_fixed_lines_leaves_output_unchanged(capsys, monkeypatch):
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    baseline = check(capsys, LOCAL, "--offline")

    fixed_lines = "ok configuration\nwarn data folder"
    assert baseline.startswith(fixed_lines + "\n")
    # Keep the same embedder on both sides of the credential comparison.
    configure_provider(monkeypatch, "  embed: {type: model2vec}")
    monkeypatch.setenv("TEST_KEY", fixed_lines)
    assert check(capsys, LOCAL, "--offline") == baseline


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


@pytest.mark.parametrize("value", [
    "warn data",
    "warn data folder",
    "warn data ",
    "fix: Run mnv sync",
    "data folder\nfix: Run",
    "create .mnv.\nok store\n",
    "ok MCP server\n",
    "Run mnv sync",
])
def test_doctor_guards_rendered_output(capsys, monkeypatch, value):
    configure_provider(monkeypatch)
    monkeypatch.setenv("TEST_KEY", value)
    output = check(capsys, LOCAL, "--offline")
    assert_variable_output_safe(output, value)
    assert output.endswith("\n")
    remedy = output.splitlines()[2].removeprefix("fix: ")
    assert remedy
    if value != "Run mnv sync":
        assert "sync" in remedy


@pytest.mark.parametrize("value", ["f", "fi", "fix", "fix:", "fix: "])
def test_remedy_prefix_survives_redaction(capsys, monkeypatch, value):
    configure_provider(monkeypatch, "" if value == "f" else 'data_dir: "missing-fix: folder"')
    monkeypatch.setenv("TEST_KEY", value)
    expected = {**LOCAL, "data folder": "warn" if value == "f" else "fail"}
    output = check(capsys, expected, "--offline")
    assert output.splitlines()[2].removeprefix("fix: ")
    assert_variable_output_safe(output, value)


def test_collection_detail_is_masked(capsys):
    capsys.readouterr()
    assert doctor._render([doctor.Check("store", detail="team")], {"team"}) == 0
    assert capsys.readouterr().out == "ok store <redacted>\n"


def test_ascii_path_collision_preserves_remedy(monkeypatch):
    configure_provider(monkeypatch, "data_dir: missing-café-test")
    value = r"caf\xe9-test"
    monkeypatch.setenv("TEST_KEY", value)
    with io.TextIOWrapper(io.BytesIO(), encoding="ascii", errors="strict") as stream:
        with monkeypatch.context() as patch:
            patch.setattr(sys, "stdout", stream)
            assert main(["doctor", "--offline"]) == 1
        stream.flush()
        output = stream.buffer.getvalue().decode("ascii")
    assert value not in output
    assert "fix: Set data_dir to a readable directory or repair missing-<redacted>." in output


def test_missing_folder_preserves_safe_remedy(capsys, monkeypatch):
    configure_provider(monkeypatch, f"data_dir: missing-{SECRET}")
    output = check(capsys, {**LOCAL, "data folder": "fail"}, "--offline")
    assert SECRET not in output
    assert "fix: Set data_dir to a readable directory or repair missing-<redacted>." in output


@pytest.mark.parametrize("value", [
    "store engineering", "engineering\nfail store", "fix: repair", "repair\n",
])
def test_render_masks_credential_across_boundaries(capsys, value):
    checks = [doctor.Check("store", detail="engineering"), doctor.Check("store", "fail", "repair")]
    capsys.readouterr()
    assert doctor._render(checks, {value}) == 1
    output = capsys.readouterr().out
    assert value not in output
    assert "fail store\nfix: " in output
    assert output.splitlines()[-1].removeprefix("fix: ")


@pytest.mark.parametrize(("value", "path"), [
    ("private", "private"),
    ("aba", "ababa"),
    ("endpoint", "endpoint"),
])
def test_partial_url_mask(capsys, monkeypatch, value, path):
    configure_provider(monkeypatch, url=f"{URL}/{path}/chat")
    monkeypatch.setenv("TEST_KEY", value)
    replay(monkeypatch, lambda request: httpx.Response(503))
    output = check(capsys, {**LOCAL, "provider summarize": "fail"})
    assert f"{URL}/<redacted>/chat" in output
    assert_variable_output_safe(output, value)


def test_combined_url_mask_collisions(capsys, monkeypatch, closed_url):
    values = {
        "embed": "ab",
        "summarize": "PATH",
        "answer": "a<redacted>b",
        "judge": "a<hidden>b",
        "classify": "a***b",
    }
    models = {}
    for role, value in values.items():
        key = f"TEST_{role.upper()}"
        monkeypatch.setenv(key, value)
        path = "aPATHb" if role == "summarize" else "safe"
        models[role] = {
            "type": "openai", "model": "sample", "api_key_env": key, "timeout_s": 1,
            "base_url": f"{closed_url}/{path}",
        }
    Path("mnv.yaml").write_text(json.dumps({"models": models}))
    expected = {**LOCAL, **{f"provider {role}": "fail" for role in values}}
    output = check(capsys, expected)
    for value in values.values():
        assert_variable_output_safe(output, value)
    for role in values:
        path = "a[masked]b" if role == "summarize" else "safe"
        assert (
            f"fail provider {role}\n"
            f"fix: Check the endpoint {closed_url}/{path}, model and API key.\n"
        ) in output


def test_fallback_marker_on_ascii_stdout(monkeypatch):
    secrets = {"ab", "PATH", "a<redacted>b", "a<hidden>b", "a***b", "a[masked]b"}
    failure = doctor.Check(
        "provider summarize", "fail", "Check the endpoint", endpoint=f"{URL}/aPATHb"
    )
    with io.TextIOWrapper(io.BytesIO(), encoding="ascii", errors="strict") as stream:
        monkeypatch.setattr("sys.stdout", stream)
        assert doctor._render([failure], secrets) == 1
        stream.flush()
        output = stream.buffer.getvalue().decode("ascii")
    assert output.startswith(f"fail provider summarize\nfix: Check the endpoint {URL}/a")
    assert output.endswith("b, model and API key.\n")
    for value in secrets:
        assert_variable_output_safe(output, value)


@pytest.mark.parametrize("value", ["endpoint http", "v1, model"])
def test_url_boundary_mask(capsys, monkeypatch, value):
    configure_provider(monkeypatch)
    monkeypatch.setenv("TEST_KEY", value)
    replay(monkeypatch, lambda request: httpx.Response(503))
    output = check(capsys, {**LOCAL, "provider summarize": "fail"})
    assert URL in output.splitlines()[-1]
    assert_variable_output_safe(output, value)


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
