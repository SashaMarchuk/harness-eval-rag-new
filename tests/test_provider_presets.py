"""Replay documented OpenAI-compatible exchanges over loopback only."""

import json
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

import httpx
import numpy as np
import pytest
import yaml

from mnv.cli import main
from mnv.config import ConfigError, load_config
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.providers import OpenAIProvider

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = json.loads((ROOT / "tests/fixtures/provider_presets.json").read_text())
DEFAULTS = {
    "ollama": ("http://localhost:11434/v1", None),
    "lmstudio": ("http://localhost:1234/v1", None),
    "vllm": ("http://localhost:8000/v1", None),
    "llamacpp": ("http://localhost:8080/v1", None),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
    "anthropic": ("https://api.anthropic.com/v1", "ANTHROPIC_API_KEY"),
}
EMBEDDERS = set(DEFAULTS) - {"anthropic", "openrouter"}


def load(tmp_path, role, options, **env):
    path = tmp_path / "mnv.yaml"
    path.write_text(yaml.safe_dump({"models": {role: options}}))
    return load_config(path, environ=env)


def test_ollama_defaults(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text("models:\n  summarize:\n    type: ollama\n    model: llama3.2\n")
    config = load_config(path, environ={})
    role = config.models["summarize"]
    assert role.provider == "openai"
    assert role.options["base_url"] == DEFAULTS["ollama"][0]
    assert not role.env_names
    assert not config.missing_environment({})


@pytest.mark.parametrize("name", DEFAULTS)
def test_readme_and_defaults(tmp_path, name):
    url, key = DEFAULTS[name]
    config = load(tmp_path, "summarize", {"type": name, "model": "sample"})
    role = config.models["summarize"]
    assert role.provider == "openai"
    assert role.options["base_url"] == url
    assert role.options.get("api_key_env") == key
    assert config.credential_names == ({key} if key else set())
    rows = [
        line
        for line in (ROOT / "README.md").read_text().splitlines()
        if line.startswith(f"| [{name}](")
    ]
    assert len(rows) == 1
    link, base, env, embed, sources, status = rows[0].strip("|").split(" | ")
    for route, example in EXAMPLES[name].items():
        label = "Chat" if route == "chat" else "Embeddings"
        request = example.get("request_source", example["source"])
        response = example["response_source"]
        if request == response:
            assert f"{label} request and reply [Provider]({request})" in sources
        else:
            assert f"{label} request [Provider]({request})" in sources
            assert f"[response shape from OpenAI reference]({response})" in sources
    if name in {"gemini", "anthropic"}:
        assert "response shape from OpenAI reference" in sources
        for example in EXAMPLES[name].values():
            assert "documents OpenAI compatibility but gives no response sample" in example["response_note"]
            assert urlsplit(example["response_source"]).hostname == "developers.openai.com"
    assert base == f"`{url}`"
    assert env == (f"`{key}`" if key else "None")
    assert embed == ("Yes" if name in EMBEDDERS else "No")
    assert status.strip() == "No"
    assert link.startswith(f" [{name}](https://")
    host = urlsplit(link.split("](")[1][:-1]).hostname
    assert set(EXAMPLES) == set(DEFAULTS)
    assert set(EXAMPLES[name]) == ({"chat", "embed"} if name in EMBEDDERS else {"chat"})
    for example in EXAMPLES[name].values():
        source = urlsplit(example["source"])
        assert source.scheme == "https"
        if name == "ollama" and source.hostname == "github.com":
            assert source.path == "/ollama/ollama/blob/main/docs/openapi.yaml"
        else:
            assert source.hostname == host or source.hostname.endswith(f".{host}")
        assert example["response_source"].startswith("https://")
        assert example["path"].startswith(urlsplit(url).path + "/")
    if name == "anthropic":
        assert role.options["json_mode"] == "prompt"


@pytest.mark.parametrize("name", DEFAULTS)
@pytest.mark.parametrize("role", ["summarize", "answer", "judge", "classify", "embed"])
def test_openai_options(tmp_path, name, role):
    if role == "embed" and name not in EMBEDDERS:
        with pytest.raises(ConfigError, match=rf"^models\.embed does not accept {name}$"):
            load(tmp_path, role, {"type": name, "model": "example"})
        return
    options = {
        "model": "example",
        "base_url": "https://example.invalid/v1",
        "api_key_env": "CUSTOM",
        "max_concurrency": 2,
        "max_retries": 0,
        "timeout_s": 10,
    }
    if role == "embed":
        options.update(
            dimensions=3, batch_size=4, query_prefix="q", document_prefix="d", max_input_chars=100
        )
    else:
        options["json_mode"] = "auto"
    explicit = load(tmp_path, role, dict(options, type="openai"))
    assert load(tmp_path, role, dict(options, type=name)) == explicit
    overrides = {
        f"MNV_MODELS__{role.upper()}__{key.upper()}": str(value) for key, value in options.items()
    }
    assert load(tmp_path, role, {"type": name}, **overrides).models == explicit.models


def test_type_switch_and_redaction(tmp_path):
    options = {"type": "gemini", "model": "sample"}
    config = load(tmp_path, "answer", options, MNV_MODELS__ANSWER__TYPE="openrouter")
    assert config.credential_names == {"OPENROUTER_API_KEY"}
    assert config.diagnostic_credential_names == {"GEMINI_API_KEY", "OPENROUTER_API_KEY"}
    with pytest.raises(ConfigError) as error:
        load(
            tmp_path,
            "answer",
            {**options, "fake_secret": 1},
            GEMINI_API_KEY="fake_secret",
            MNV_MODELS__ANSWER__TYPE="ollama",
        )
    assert "fake_secret" not in str(error.value)


@pytest.mark.parametrize("name", ["openai", "ollama"])
def test_type_override_cannot_hide_invalid_file_key(tmp_path, name):
    with pytest.raises(ConfigError, match=r"^unknown key models\.summarize\.argv$"):
        load(
            tmp_path,
            "summarize",
            {"type": name, "argv": ["echo"]},
            MNV_MODELS__SUMMARIZE__TYPE="command",
        )


def test_missing_preset_model_at_completeness_check(tmp_path):
    config = load(tmp_path, "answer", {"type": "ollama"})
    assert config.models["answer"].provider == "openai"
    with pytest.raises(ConfigError, match=r"models\.answer\.model"):
        config.validate_complete()


@pytest.mark.parametrize(
    "options",
    [
        {"type": "ollama", "model": "x", "timeout_s": 0},
        {"type": "unknown"},
        {"type": []},
        {"type": {}},
    ],
)
def test_invalid_preset(tmp_path, options):
    with pytest.raises(ConfigError, match="models.answer"):
        load(tmp_path, "answer", options)


@pytest.mark.parametrize("name", sorted(set(DEFAULTS) - EMBEDDERS))
def test_chat_only_embed_cli(tmp_path, capsys, name):
    path = tmp_path / "mnv.yaml"
    path.write_text(f"models: {{embed: {{type: {name}, model: example}}}}")
    assert main(["--config", str(path), "config", "check"]) == 1
    assert capsys.readouterr().err.splitlines() == [
        f"mnv: error: models.embed does not accept {name}. Check the file selected by --config and retry."
    ]


@pytest.fixture
def replay(monkeypatch):
    requests = []
    replies = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            headers = {k.lower(): v for k, v in self.headers.items()}
            requests.append((self.command, self.path, headers, body))
            response = json.dumps(replies.pop(0)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        origin = f"http://127.0.0.1:{server.server_port}"
        send = httpx.Client.send

        def guarded(client, request, **kwargs):
            assert str(request.url).startswith(origin + "/")
            return send(client, request, **kwargs)

        monkeypatch.setattr(httpx.Client, "send", guarded)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield origin, replies, requests
            assert not replies
        finally:
            server.shutdown()
            thread.join()


def check_request(request, example, body):
    method, path, headers, actual = request
    assert method == example["method"]
    assert path == example["path"]
    assert actual == body
    if "authorization" in headers:
        assert headers["authorization"] == "Bearer test-key"
        headers["authorization"] = "Bearer <key>"
    expected = {k.lower(): v for k, v in example["headers"].items()}
    for transport_header in (
        "host",
        "content-length",
        "accept",
        "user-agent",
        "accept-encoding",
        "connection",
    ):
        if transport_header not in expected:
            headers.pop(transport_header, None)
    assert headers == expected


@pytest.mark.parametrize("name", DEFAULTS)
@pytest.mark.parametrize("role", ["summarize", "embed"])
def test_contract(tmp_path, monkeypatch, replay, name, role):
    if role == "embed" and name not in EMBEDDERS:
        with pytest.raises(ConfigError, match=rf"^models\.embed does not accept {name}$"):
            load(tmp_path, role, {"type": name, "model": "example"})
        return
    example = EXAMPLES[name]["chat" if role == "summarize" else "embed"]
    body = example["body"]
    options = {"type": name, "model": body["model"]}
    if "dimensions" in body:
        options["dimensions"] = body["dimensions"]
    if (name, role) == ("lmstudio", "summarize"):
        compat = "https://lmstudio.ai/docs/developer/openai-compat"
        assert example["source"] == compat
        assert example["request_source"] == f"{compat}/chat-completions"
        assert example["response_source"] == (
            "https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create"
        )
        assert body == {
            "model": "model-identifier",
            "messages": [
                {"role": "system", "content": "Always answer in rhymes."},
                {"role": "user", "content": "Introduce yourself."},
            ],
            "temperature": 0.7,
        }
    if (name, role) == ("vllm", "embed"):
        reference = "https://docs.vllm.ai/en/latest/models/pooling_models/embed/#openai-compatible-embeddings-api"
        assert example["request_source"] == reference
        assert example["response_source"] == reference
        assert body == {
            "input": "Follow the white rabbit.",
            "model": "jinaai/jina-embeddings-v3",
            "encoding_format": "float",
            "dimensions": 32,
        }
        reply = example["response"]
        assert reply["model"] == body["model"]
        assert reply["usage"]["total_tokens"] == 8
        assert len(reply["data"][0]["embedding"]) == body["dimensions"]
    if "Authorization" in example["headers"] and DEFAULTS[name][1] is None:
        options["api_key_env"] = "LOCAL_TEST_KEY"
    config = load(tmp_path, role, options).models[role]
    assert config.options["base_url"] == DEFAULTS[name][0]
    for key in config.env_names:
        monkeypatch.setenv(key, "test-key")
    origin, replies, requests = replay
    config.options["base_url"] = origin + urlsplit(config.options["base_url"]).path
    response = example["response"]
    if role == "summarize":
        replies.append(response)
        with OpenAIProvider(role, config) as provider:
            args = {k: v for k, v in body.items() if k != "model"}
            assert provider.chat(**args) == response["choices"][0]["message"]["content"]
    else:
        # Replay the published payload before checking the embedder's batched form.
        replies.append(response)
        with OpenAIProvider(role, config) as provider:
            parsed = provider.post("embeddings", body)
            assert len(parsed["data"]) == len(response["data"])
        check_request(requests.pop(0), example, body)
        inputs = body["input"]
        if isinstance(inputs, str):
            inputs = [inputs]
        body = {**body, "input": inputs, "encoding_format": "float"}
        replies.extend([{"data": response["data"][:1]}, response])
        with closing(OpenAIEmbedder(config)) as provider:
            expected = np.array([item["embedding"] for item in response["data"]])
            expected /= np.linalg.norm(expected, axis=1, keepdims=True)
            np.testing.assert_allclose(provider.embed(inputs), expected)
        check_request(requests.pop(0), example, {**body, "input": ["dimension probe"]})
    check_request(requests.pop(0), example, body)
    assert not requests
