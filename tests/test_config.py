import pytest

from mnv.config import ConfigError, load_config
from mnv.windows import LayerSettings


def test_answer_settings(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text("{}")
    assert vars(load_config(path, environ={}).answer) == {
        "retrieve_k": 20, "context_k": 8, "max_context_tokens": 6000,
        "rerank": "off", "support_check": False, "support_threshold": 0.5,
        "min_similarity": None, "min_relevance": 0.5,
    }
    path.write_text("""
answer:
  retrieve_k: 7
  context_k: 2
  max_context_tokens: 500
  rerank: classify
  support_check: on
  support_threshold: 0.75
  min_similarity: 0.99
  min_relevance: 0.4
""")
    config = load_config(path, environ={"MNV_ANSWER__CONTEXT_K": "3"})
    assert vars(config.answer) == {
        "retrieve_k": 7, "context_k": 3, "max_context_tokens": 500,
        "rerank": "classify", "support_check": True, "support_threshold": 0.75,
        "min_similarity": 0.99, "min_relevance": 0.4,
    }
    config = load_config(path, environ={
        "MNV_ANSWER__SUPPORT_CHECK": "off", "MNV_ANSWER__MIN_SIMILARITY": "off",
    })
    assert config.answer.support_check is False
    assert config.answer.min_similarity is None


@pytest.mark.parametrize("setting", [
    "retrieve_k: 0", "context_k: true", "max_context_tokens: 1.5", "rerank: yes",
    "support_check: 1", "support_threshold: 1.01", "min_similarity: .nan",
    "min_relevance: -1", "unknown: 2",
])
def test_bad_answer_settings(tmp_path, setting):
    path = tmp_path / "mnv.yaml"
    path.write_text(f"answer: {{{setting}}}")
    with pytest.raises(ConfigError, match="answer"):
        load_config(path, environ={})


def test_shared_server_settings(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text("{}")
    defaults = load_config(path, environ={})
    assert defaults.server.allowed_hosts == ("127.0.0.1:*", "localhost:*")
    assert defaults.server.allowed_origins == ()
    assert defaults.audit.log_queries is False
    assert defaults.limits.max_response_chars == 20000
    assert defaults.limits.timeout_s == 10
    assert defaults.limits.requests_per_minute is None

    path.write_text("""
server:
  allowed_hosts: ["example.org:443", "[::1]:*"]
  allowed_origins: ["https://example.org"]
audit: {log_queries: true}
limits: {max_response_chars: 700, timeout_s: 1.5, requests_per_minute: 12}
""")
    config = load_config(path, environ={})
    assert config.server.allowed_hosts == ("example.org:443", "[::1]:*")
    assert config.server.allowed_origins == ("https://example.org",)
    assert config.audit.log_queries is True
    assert config.limits.max_response_chars == 700
    assert config.limits.timeout_s == 1.5
    assert config.limits.requests_per_minute == 12
    config = load_config(path, environ={
        "MNV_AUDIT__LOG_QUERIES": "false",
        "MNV_LIMITS__MAX_RESPONSE_CHARS": "500",
        "MNV_LIMITS__TIMEOUT_S": "3",
        "MNV_LIMITS__REQUESTS_PER_MINUTE": "null",
    })
    assert config.audit.log_queries is False
    assert config.limits.max_response_chars == 500
    assert config.limits.timeout_s == 3
    assert config.limits.requests_per_minute is None


@pytest.mark.parametrize(("key", "value"), [
    ("server.allowed_hosts", "localhost"),
    ("server.allowed_hosts", "[false]"),
    ("server.allowed_hosts", '["localhost:0"]'),
    ("server.allowed_hosts", '["localhost:65536"]'),
    ("server.allowed_hosts", '["localhost:abc"]'),
    ("server.allowed_hosts", '["*:443"]'),
    ("server.allowed_origins", '[" "]'),
    ("server.allowed_origins", "[42]"),
    ("server.api_key", "test"),
    ("audit.log_queries", "1"),
    ("limits.max_response_chars", "0"),
    ("limits.timeout_s", ".inf"),
    ("limits.timeout_s", "false"),
    ("limits.requests_per_minute", "-1"),
    ("limits.unknown", "1"),
])
def test_invalid_shared_server_setting(tmp_path, key, value):
    path = tmp_path / "mnv.yaml"
    section, name = key.split(".")
    path.write_text(f"{section}:\n  {name}: {value}")
    with pytest.raises(ConfigError, match=key):
        load_config(path, environ={})


@pytest.mark.parametrize("name", [
    "SERVER__ALLOWED_HOSTS", "SERVER__ALLOWED_ORIGINS", "AUDIT__LOG_QUERIES",
    "LIMITS__TIMEOUT_S", "LIMITS__REQUESTS_PER_MINUTE", "LIMITS__UNKNOWN",
])
def test_invalid_shared_server_override(tmp_path, name):
    path = tmp_path / "mnv.yaml"
    path.write_text("{}")
    with pytest.raises(ConfigError, match=name.lower().replace("__", ".")):
        load_config(path, environ={"MNV_" + name: "0"})


def test_search_result_limit(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text("{}")
    assert load_config(path, environ={}).limits.max_results == 50
    path.write_text("limits: {max_results: 7}")
    assert load_config(path, environ={}).limits.max_results == 7
    config = load_config(path, environ={"MNV_LIMITS__MAX_RESULTS": "3"})
    assert config.limits.max_results == 3


@pytest.mark.parametrize("value", ["false", "0", "-1", "3.5", "null", "invalid"])
def test_invalid_search_result_limit(tmp_path, value):
    path = tmp_path / "mnv.yaml"
    path.write_text(f"limits: {{max_results: {value}}}")
    with pytest.raises(ConfigError, match=r"limits\.max_results"):
        load_config(path, environ={})


def test_model_override_without_declared_provider(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text("models: {summarize: {model: small}}", encoding="utf-8")
    config = load_config(path, environ={"MNV_MODELS__SUMMARIZE__MODEL": "large"})

    assert config.models["summarize"].options["model"] == "large"
    assert config.models["embed"].provider == "off"


def test_timeout_override_and_typo(tmp_path):
    path = tmp_path / "mnv.yaml"
    environ = {"MNV_MODELS__SUMMARIZE__TIMEOUT_S": "30"}
    path.write_text("models: {summarize: {type: openai, timout_s: 5}}", encoding="utf-8")
    with pytest.raises(ConfigError, match=r"models\.summarize\.timout_s"):
        load_config(path, environ=environ)
    with pytest.raises(ConfigError, match=r"models\.summarize\.timout_s"):
        load_config(path, environ={"MNV_MODELS__SUMMARIZE": "off"})

    path.write_text("models: {summarize: {type: openai}}", encoding="utf-8")
    role = load_config(path, environ=environ).models["summarize"]
    assert role.options["timeout_s"] == 30
    assert type(role.options["timeout_s"]) is int


@pytest.mark.parametrize("value", ["off", '"off"'])
def test_explicit_role_map_defaults_omitted_roles_to_off(tmp_path, value):
    path = tmp_path / "mnv.yaml"
    path.write_text(f"models: {{answer: {value}}}", encoding="utf-8")

    config = load_config(path, environ={})
    assert config.models["translate"].provider == "local"
    assert all(role.provider == "off" for name, role in config.models.items() if name != "translate")


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("models: {embed: false}", "models.embed"),
        ("models: {embed: {type: command}}", "embed does not accept command"),
        ("models: {answer: {max_retries: true}}", "models.answer.max_retries"),
        ("models: {answer: {argv: [echo, 1]}}", "models.answer.argv"),
        ("models: {answer: {type: openai, json_mode: bad}}", "models.answer.json_mode"),
        ("models: {answer: {dimensions: 8}}", "models.answer.dimensions"),
        ("models: {embed: {type: hash, model: wrong}}", "models.embed.model"),
        ("models: {answer: {api_key_env: 'invalid name'}}", "models.answer.api_key_env"),
        ("models: [synthetic-secret", "invalid configuration YAML at line"),
        ("models: !unsafe synthetic-secret", "invalid configuration YAML at line"),
        ("models: {answer: {key_typo: 1}, answer: off}", "duplicate configuration key"),
    ],
)
def test_invalid_file_is_safe_to_report(tmp_path, text, message):
    path = tmp_path / "mnv.yaml"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(ConfigError) as error:
        load_config(path, environ={})
    assert message in str(error.value)
    assert "synthetic-secret" not in str(error.value)
    assert len(str(error.value).splitlines()) == 1


@pytest.mark.parametrize(
    ("name", "value", "path"),
    [
        ("MNV_MODELS__ANSWER__TIMOUT_S", "30", "models.answer.timout_s"),
        ("MNV_MODELS__ANSWER__TIMEOUT_S", "[30]", "models.answer.timeout_s"),
        ("MNV_MODELS__ANSWER__TIMEOUT_S", "'30'", "models.answer.timeout_s"),
        ("MNV_MODELS__ANSWER__ARGV", "[fake]", "models.answer.argv"),
    ],
)
def test_invalid_environment_override(tmp_path, name, value, path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ConfigError) as error:
        load_config(environ={name: value})
    assert path in str(error.value)


def test_provider_defaults_and_completeness_after_override(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text(
        "models:\n"
        "  embed: {type: openai, base_url: 'http://unused'}\n"
        "  answer: {type: command, argv: [fake, '']}\n",
        encoding="utf-8",
    )

    incomplete = load_config(path, environ={})
    with pytest.raises(ConfigError, match=r"models\.embed\.model"):
        incomplete.validate_complete()
    config = load_config(
        path,
        environ={"MNV_MODELS__EMBED__MODEL": "example", "MNV_MODELS__EMBED__DIMENSIONS": "512"},
    )
    config.validate_complete()
    assert config.models["embed"].options == {
        "base_url": "http://unused",
        "model": "example",
        "dimensions": 512,
        "batch_size": 32,
        "max_input_chars": 4000,
        "timeout_s": 60,
        "max_concurrency": 4,
        "max_retries": 3,
    }
    assert config.models["answer"].options == {
        "argv": ["fake", ""],
        "timeout_s": 600,
        "max_concurrency": 1,
    }


@pytest.mark.parametrize("replacement", ["reference", "role"])
def test_superseded_credential_reference_releases_scalar_override(tmp_path, replacement):
    path = tmp_path / "mnv.yaml"
    path.write_text(
        "models: {answer: {type: openai, base_url: local, model: example, "
        "timeout_s: 60, api_key_env: MNV_MODELS__JUDGE__TIMEOUT_S}, "
        "judge: {type: openai, base_url: local, model: example}}",
        encoding="utf-8",
    )
    environ = {"MNV_MODELS__JUDGE__TIMEOUT_S": "30"}
    if replacement == "reference":
        environ.update(MNV_MODELS__ANSWER__API_KEY_ENV="'NEW_KEY'", NEW_KEY="synthetic-credential")
    else:
        environ["MNV_MODELS__ANSWER"] = "off"

    config = load_config(path, environ=environ)

    assert config.credential_names == ({"NEW_KEY"} if replacement == "reference" else set())
    assert config.models["judge"].options["timeout_s"] == 30
    assert type(config.models["judge"].options["timeout_s"]) is int


def test_layers_settings_defaults_file_and_override(tmp_path, monkeypatch):
    """D-01: the spec defaults, then the file, then `MNV_LAYERS__<KEY>` overrides."""
    monkeypatch.chdir(tmp_path)
    assert load_config(environ={}).layers == LayerSettings(200, 60, 15)

    path = tmp_path / "mnv.yaml"
    path.write_text("layers: {window_max_tokens: 100}\n", encoding="utf-8")
    assert load_config(path, environ={}).layers == LayerSettings(100, 60, 15)

    layers = load_config(path, environ={"MNV_LAYERS__WINDOW_MAX_TOKENS": "120"}).layers
    assert layers == LayerSettings(120, 60, 15)
    assert type(layers.window_max_tokens) is int

    # D-15 lower bounds are accepted.
    path.write_text(
        "layers: {window_max_tokens: 50, overlap_max_tokens: 0, segment_max_windows: 6}\n",
        encoding="utf-8",
    )
    assert load_config(path, environ={}).layers == LayerSettings(50, 0, 6)
    environ = {"MNV_LAYERS__OVERLAP_MAX_TOKENS": "49"}
    assert load_config(path, environ=environ).layers == LayerSettings(50, 49, 6)


@pytest.mark.parametrize(
    ("text", "environ", "message"),
    [
        (None, {"MNV_LAYERS__X": "1"}, "unknown key layers.x"),
        (None, {"MNV_LAYERS": "3"}, "unknown key layers"),
        (
            None,
            {"MNV_LAYERS__WINDOW_MAX_TOKENS__X": "1"},
            "unknown key layers.window_max_tokens.x",
        ),
        ("layers: {windo_max_tokens: 100}", {}, "unknown key layers.windo_max_tokens"),
        ("layers: 3", {}, "layers must be a mapping"),
        ("layers:", {}, "layers must be a mapping"),
        (None, {"MNV_LAYERS__WINDOW_MAX_TOKENS": "true"}, "layers.window_max_tokens"),
        (None, {"MNV_LAYERS__WINDOW_MAX_TOKENS": "abc"}, "layers.window_max_tokens"),
        (None, {"MNV_LAYERS__WINDOW_MAX_TOKENS": "100.0"}, "layers.window_max_tokens"),
        (None, {"MNV_LAYERS__WINDOW_MAX_TOKENS": "49"}, "layers.window_max_tokens"),
        ("layers: {window_max_tokens: true}", {}, "layers.window_max_tokens"),
        (None, {"MNV_LAYERS__OVERLAP_MAX_TOKENS": "-1"}, "layers.overlap_max_tokens"),
        (
            "layers: {window_max_tokens: 100, overlap_max_tokens: 100}",
            {},
            "layers.overlap_max_tokens",
        ),
        # The default overlap of 60 is not below a window of 60 (cross-field rule).
        ("layers: {window_max_tokens: 60}", {}, "layers.overlap_max_tokens"),
        # Each key's own rule is checked before the cross-field rule.
        (
            "layers: {window_max_tokens: 49, overlap_max_tokens: 60}",
            {},
            "layers.window_max_tokens",
        ),
        (None, {"MNV_LAYERS__SEGMENT_MAX_WINDOWS": "5"}, "layers.segment_max_windows"),
        ("layers: {segment_max_windows: false}", {}, "layers.segment_max_windows"),
    ],
)
def test_layers_invalid_values(tmp_path, monkeypatch, text, environ, message):
    """D-15: one configuration error that names the key at fault."""
    monkeypatch.chdir(tmp_path)
    if text is not None:
        (tmp_path / "mnv.yaml").write_text(text + "\n", encoding="utf-8")

    with pytest.raises(ConfigError) as error:
        load_config(environ=environ)
    expected = message if " " in message else f"{message} has an invalid value"
    assert str(error.value) == expected


@pytest.mark.parametrize(
    ("text", "environ"),
    [
        ("layers: {synthetic-layer-secret: 1}", {}),
        ("", {"MNV_LAYERS__SYNTHETIC-LAYER-SECRET": "1"}),
    ],
    ids=["file", "environment"],
)
def test_layers_unknown_key_redacts_credential(tmp_path, text, environ):
    """T-38-12: a credential value used as a `layers` key name is never printed."""
    path = tmp_path / "mnv.yaml"
    path.write_text(
        "models: {answer: {type: openai, base_url: local, model: example, api_key_env: KEY}}\n"
        + text + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ConfigError) as error:
        load_config(path, environ={"KEY": "synthetic-layer-secret", **environ})
    assert str(error.value) == "unknown key <redacted>"


@pytest.mark.parametrize("weight", ["0", "1", "0.3"])
def test_search_settings(tmp_path, weight):
    path = tmp_path / "mnv.yaml"
    path.write_text(f"search: {{fusion: convex, keyword_weight: {weight}}}")
    assert load_config(path, environ={}).search.keyword_weight == float(weight)
    settings = load_config(path, environ={
        "MNV_SEARCH__FUSION": "rrf", "MNV_SEARCH__KEYWORD_WEIGHT": "0.5",
    }).search
    assert (settings.fusion, settings.keyword_weight) == ("rrf", 0.5)


@pytest.mark.parametrize("value", ["fusion: bad", "keyword_weight: -0.1", "keyword_weight: 1.1",
                                   "keyword_weight: .nan", "keyword_weight: .inf", "keyword_weight: true"])
def test_invalid_search(tmp_path, value):
    path = tmp_path / "mnv.yaml"
    path.write_text(f"search: {{{value}}}")
    with pytest.raises(ConfigError):
        load_config(path, environ={})


def test_ranking_defaults():
    import json
    from pathlib import Path

    audit = Path(__file__).resolve().parents[1] / "docs/audit"
    settings = load_config(environ={}).search
    assert settings.keyword_weight == json.loads((audit / "fusion-tuning.json").read_text())["default_weight"]
    assert f"Default fusion is `{settings.fusion}`" in (audit / "ranking.md").read_text()


def test_local_rerank_override(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text("answer: {rerank: local}")
    assert load_config(path, environ={}).answer.rerank == "local"
    assert load_config(path, environ={"MNV_ANSWER__RERANK": "off"}).answer.rerank == "off"
