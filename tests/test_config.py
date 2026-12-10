import pytest

from mnv.config import ConfigError, load_config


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
    assert all(role.provider == "off" for role in config.models.values())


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
