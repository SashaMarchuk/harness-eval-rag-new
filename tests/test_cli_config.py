import base64
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from mnv.cli import main

SECRET = "synthetic-check-credential"
ANSWER = "models: {answer: {type: openai, base_url: 'http://127.0.0.1:1/v1', model: example"


def _check(
    cwd: Path, *options: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(Path(sys.executable).with_name("mnv")), *options, "config", "check"],
        cwd=cwd,
        env=None if env is None else {"MNV_HOME": os.environ["MNV_HOME"], **env},
        capture_output=True,
        text=True,
        check=False,
    )


def test_config_check_defaults(tmp_path, monkeypatch, capsys):
    result = _check(tmp_path, env={})

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "embed: model2vec",
        "summarize: off",
        "answer: off",
        "judge: off",
        "classify: off",
        "translate: local",
    ]

    monkeypatch.chdir(tmp_path)
    with (
        patch.dict("os.environ", {}, clear=True),
        patch("subprocess.Popen", side_effect=AssertionError("unexpected command")),
    ):
        assert main(["config", "check"]) == 0
    assert capsys.readouterr() == (result.stdout, result.stderr)


@pytest.mark.parametrize("declaration", [
    "{type: command}",
    '{type: command, argv: ["unused"], output_field: structured_output}',
])
def test_config_check_rejects_command_embedder(tmp_path, declaration):
    (tmp_path / "mnv.yaml").write_text(
        f"models: {{embed: {declaration}}}", encoding="utf-8",
    )
    result = _check(tmp_path, env={})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: models.embed does not accept command. Check mnv.yaml and retry."]


def test_config_check_explicit_hash(tmp_path):
    (tmp_path / "selected.yaml").write_text("models: {embed: {type: hash}}", encoding="utf-8")
    result = _check(tmp_path, "--config", "selected.yaml")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "embed: hash",
        "summarize: off",
        "answer: off",
        "judge: off",
        "classify: off",
        "translate: local",
    ]


def test_config_check_lookup_order(tmp_path, monkeypatch):
    (tmp_path / "mnv.yaml").write_text("models: {embed: {type: model2vec}}", encoding="utf-8")
    (tmp_path / "other.yaml").write_text("models: {embed: {type: hash}}", encoding="utf-8")
    (tmp_path / "explicit.yaml").write_text("models: {embed: off}", encoding="utf-8")
    monkeypatch.setenv("MNV_CONFIG", "other.yaml")

    selected = _check(tmp_path)
    assert selected.returncode == 0, selected.stderr
    assert selected.stdout.splitlines()[0] == "embed: hash"

    explicit = _check(tmp_path, "--config", "explicit.yaml")
    assert explicit.returncode == 0, explicit.stderr
    assert explicit.stdout.splitlines()[0] == "embed: off"

    missing = _check(tmp_path, "--config", "missing.yaml")
    assert missing.returncode == 1
    assert missing.stdout == ""
    assert missing.stderr.splitlines() == [
        "mnv: error: cannot read configuration file. Check the file selected by --config and retry."
    ]

    monkeypatch.delenv("MNV_CONFIG")
    fallback = _check(tmp_path)
    assert fallback.returncode == 0, fallback.stderr
    assert fallback.stdout.splitlines()[0] == "embed: model2vec"


def test_config_check_diagnostic_uses_path_without_value(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        "models: {summarize: {type: openai, timout_s: synthetic-secret}}", encoding="utf-8"
    )
    result = _check(tmp_path)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: unknown key models.summarize.timout_s. Check mnv.yaml and retry."]


@pytest.mark.parametrize(
    ("config", "env", "diagnostic", "role_line"),
    [
        pytest.param(
            ANSWER + ", api_key_env: TEST_KEY}}",
            {"TEST_KEY": SECRET},
            None,
            "answer: openai (env: TEST_KEY)",
            id="present",
        ),
        pytest.param(
            ANSWER + ", api_key_env: MNV_TEST_KEY}}",
            {"MNV_TEST_KEY": SECRET},
            None,
            "answer: openai (env: MNV_TEST_KEY)",
            id="prefixed",
        ),
        pytest.param(
            ANSWER + ", api_key_env: TEST_KEY}}",
            {"MNV_MODELS__ANSWER__API_KEY_ENV": "MNV_TEST_KEY", "MNV_TEST_KEY": SECRET},
            None,
            "answer: openai (env: MNV_TEST_KEY)",
            id="overridden-name",
        ),
        pytest.param(
            ANSWER + ", api_key_env: MISSING_KEY}}",
            {},
            "models.answer requires environment variable MISSING_KEY",
            "answer: openai (env: MISSING_KEY)",
            id="missing-complete",
        ),
        pytest.param(
            "models: {answer: {api_key_env: MISSING_KEY}}",
            {},
            "models.answer requires environment variable MISSING_KEY",
            "answer: unconfigured (env: MISSING_KEY)",
            id="missing-partial",
        ),
        pytest.param(
            "models: {answer: {api_key_env: TEST_KEY}}",
            {"TEST_KEY": SECRET},
            "missing required key models.answer.type",
            "answer: unconfigured (env: TEST_KEY)",
            id="present-partial",
        ),
        pytest.param(
            ANSWER + f", api_key: {SECRET}}}}}",
            {"TEST_KEY": SECRET},
            "unknown key models.answer.api_key",
            None,
            id="inline-credential",
        ),
        pytest.param(
            ANSWER + f", timeout_s: {SECRET}}}}}",
            {"TEST_KEY": SECRET},
            "models.answer.timeout_s has an invalid value",
            None,
            id="invalid-field",
        ),
        pytest.param(
            ANSWER + f", api_key_env: {SECRET}}}}}",
            {},
            "models.answer.api_key_env has an invalid value",
            None,
            id="invalid-name",
        ),
        pytest.param(
            ANSWER + f', api_key_env: "{SECRET}',
            {"TEST_KEY": SECRET},
            "invalid configuration YAML",
            None,
            id="malformed",
        ),
        pytest.param(
            'models: {answer: {type: command, argv: ["./must-not-run"]}}',
            {},
            None,
            "answer: command",
            id="command",
        ),
    ],
)
def test_config_check_secret_sinks(
    tmp_path, monkeypatch, caplog, capsys, config, env, diagnostic, role_line
):
    def inventory():
        return {
            path.relative_to(tmp_path): path.read_bytes() if path.is_file() else None
            for path in tmp_path.rglob("*")
        }

    (tmp_path / "mnv.yaml").write_text(config, encoding="utf-8")
    (tmp_path / "must-not-run").write_text("#!/bin/sh\ntouch command-ran\n", encoding="utf-8")
    (tmp_path / "must-not-run").chmod(0o700)
    before = inventory()
    result = _check(tmp_path, env=env)

    monkeypatch.chdir(tmp_path)
    with (
        patch.dict("os.environ", env, clear=True),
        patch("socket.socket.connect", side_effect=AssertionError("unexpected network call")),
        patch("subprocess.Popen", side_effect=AssertionError("unexpected command")),
    ):
        exit_code = main(["config", "check"])
    captured = capsys.readouterr()
    after = inventory()

    for stream in (result.stdout, result.stderr, captured.out, captured.err, caplog.text):
        assert SECRET not in stream
    for path, content in after.items():
        if content is not None and content != before.get(path):
            assert SECRET.encode() not in content
    assert after == before
    assert (exit_code, captured.out, captured.err) == (result.returncode, result.stdout, result.stderr)
    if diagnostic is not None:
        assert result.returncode == 1
        if role_line is None:
            assert result.stdout == ""
        else:
            assert role_line in result.stdout.splitlines()
        (line,) = result.stderr.splitlines()
        assert line.startswith(f"mnv: error: {diagnostic}")
    else:
        assert result.returncode == 0, result.stderr
        assert result.stderr == ""
        assert role_line in result.stdout.splitlines()


@pytest.mark.parametrize("scalar", ["!!int ''", "!!float ''", "!!timestamp invalid"])
@pytest.mark.parametrize("source", ["file", "environment"])
def test_invalid_tagged_scalar_has_one_diagnostic(tmp_path, scalar, source):
    if source == "file":
        (tmp_path / "mnv.yaml").write_text(f"models: {{answer: {{timeout_s: {scalar}}}}}")
        result = _check(tmp_path, env={})
        context = "configuration YAML"
    else:
        result = _check(tmp_path, env={"MNV_MODELS__ANSWER__TIMEOUT_S": scalar})
        context = "YAML scalar for models.answer.timeout_s"
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [f"mnv: error: invalid {context}. Check mnv.yaml and retry."]


@pytest.mark.parametrize(
    ("key", "diagnostic_key"),
    [
        ("time.out_s", "time.out_s"),
        ("time out_s", "time out_s"),
        (r"time\nout_s", r"time\nout_s"),
        (r"time\nout\textra", r"time\nout\textra"),
        (r"time\nout\e[31m", r"time\nout\x1b[31m"),
        (r"time\tout_s", r"time\tout_s"),
        (r"time\\tout_s", r"time\\tout_s"),
        (r"time\e[31m", r"time\x1b[31m"),
        (r"time\aout_s", r"time\x07out_s"),
    ],
)
def test_config_check_keeps_unknown_key_diagnostic_on_one_line(tmp_path, key, diagnostic_key):
    (tmp_path / "mnv.yaml").write_text(
        f'models: {{summarize: {{"{key}": "{SECRET}"}}}}', encoding="utf-8"
    )

    result = _check(tmp_path, env={})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        f"mnv: error: unknown key models.summarize.{diagnostic_key}. Check mnv.yaml and retry."
    ]


def test_config_check_reports_all_role_variables_when_earlier_one_is_missing(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        """
models:
  answer: {type: openai, base_url: local, model: example, api_key_env: ANSWER_ENV}
  judge: {type: openai, base_url: local, model: example, api_key_env: JUDGE_ENV}
  classify: {type: openai, base_url: local, model: example, api_key_env: CLASSIFY_ENV}
""",
        encoding="utf-8",
    )

    result = _check(tmp_path, env={"JUDGE_ENV": SECRET})

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "embed: off",
        "summarize: off",
        "answer: openai (env: ANSWER_ENV)",
        "judge: openai (env: JUDGE_ENV)",
        "classify: openai (env: CLASSIFY_ENV)",
        "translate: local",
    ]
    assert result.stderr.splitlines() == [
        "mnv: error: models.answer requires environment variable ANSWER_ENV. Set it and retry.",
        "mnv: error: models.classify requires environment variable CLASSIFY_ENV. Set it and retry.",
    ]
    assert SECRET not in result.stdout + result.stderr


@pytest.mark.parametrize(
    "source", ["file", "override", "numeric", "hex", "binary", "override-key", "override-path"]
)
def test_config_check_redacts_credentials_from_unknown_key_diagnostics(tmp_path, source):
    env = {"TEST_KEY": SECRET}
    if source == "file":
        config = ANSWER + f', api_key_env: TEST_KEY, "prefix-{SECRET}": harmless}}}}'
    elif source == "override":
        config = ANSWER + f', "{SECRET}": harmless}}}}'
        env["MNV_MODELS__ANSWER__API_KEY_ENV"] = "TEST_KEY"
    elif source == "numeric":
        config = ANSWER + ", api_key_env: TEST_KEY, 123456: harmless}}"
        env["TEST_KEY"] = "123456"
    elif source == "hex":
        config = ANSWER + ", api_key_env: TEST_KEY, 0x1e240: harmless}}"
        env["TEST_KEY"] = "123456"
    elif source == "binary":
        encoded = base64.b64encode(SECRET.encode()).decode()
        config = ANSWER + f", api_key_env: TEST_KEY, !!binary {encoded}: harmless}}}}"
    elif source == "override-path":
        config = ANSWER + ", api_key_env: TEST_KEY}}"
        env.update(TEST_KEY="SYNTHETIC__CREDENTIAL", MNV_MODELS__ANSWER__SYNTHETIC__CREDENTIAL="ignored")
    else:
        config = ANSWER + ", api_key_env: TEST_KEY}}"
        env.update(TEST_KEY="SYNTHETIC_CREDENTIAL", MNV_MODELS__ANSWER__SYNTHETIC_CREDENTIAL="ignored")
    (tmp_path / "mnv.yaml").write_text(config, encoding="utf-8")

    result = _check(tmp_path, env=env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: unknown key <redacted>. Check mnv.yaml and retry."]
    assert env["TEST_KEY"].lower() not in result.stderr.lower()


@pytest.mark.parametrize("key", ["123", "-1", "1.5"])
def test_config_check_identifies_unknown_numeric_key(tmp_path, key):
    (tmp_path / "mnv.yaml").write_text(
        f'models: {{answer: {{{key}: "{SECRET}"}}}}', encoding="utf-8"
    )

    result = _check(tmp_path, env={})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [f"mnv: error: unknown key models.answer.{key}. Check mnv.yaml and retry."]


def test_config_check_reports_names_for_incomplete_role_with_present_secret(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        "models: {answer: {api_key_env: TEST_KEY}}", encoding="utf-8"
    )

    result = _check(tmp_path, env={"TEST_KEY": SECRET})

    assert result.returncode == 1
    assert "answer: unconfigured (env: TEST_KEY)" in result.stdout.splitlines()
    assert result.stderr.splitlines() == ["mnv: error: missing required key models.answer.type. Check mnv.yaml and retry."]
    assert SECRET not in result.stdout + result.stderr


@pytest.mark.parametrize("digit", ["a", "b"])
def test_config_check_handles_oversized_numeric_key(tmp_path, digit):
    key = "0x" + digit * 4000
    (tmp_path / "mnv.yaml").write_text(
        f"models:\n  answer:\n    ? {key}\n    : harmless\n", encoding="utf-8"
    )

    result = _check(tmp_path, env={"PYTHONINTMAXSTRDIGITS": "4300"})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        f"mnv: error: unknown key models.answer.{key}. Check mnv.yaml and retry."
    ]


@pytest.mark.parametrize("key", ["true", "FALSE", "yes", "null", "~", "2026-12-10"])
def test_config_check_preserves_printable_yaml_scalar_key(tmp_path, key):
    (tmp_path / "mnv.yaml").write_text(
        f'models: {{answer: {{{key}: "{SECRET}"}}}}', encoding="utf-8"
    )

    result = _check(tmp_path, env={})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [f"mnv: error: unknown key models.answer.{key}. Check mnv.yaml and retry."]


def test_config_check_redacts_typed_yaml_key_when_it_is_a_credential(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        ANSWER + ", api_key_env: TEST_KEY, 2026-12-10: harmless}}", encoding="utf-8"
    )

    result = _check(tmp_path, env={"TEST_KEY": "2026-12-10"})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: unknown key <redacted>. Check mnv.yaml and retry."]


@pytest.mark.parametrize(
    ("handler", "args"),
    [
        ("_run_search", ["search", "billing"]),
        ("_run_semantic", ["semantic", "billing"]),
        ("_run_eval", ["eval"]),
        ("_run_mcp", ["mcp"]),
        ("_run_serve", ["serve"]),
    ],
)
def test_global_config_is_validated_before_dispatch(tmp_path, monkeypatch, capsys, handler, args):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "invalid.yaml").write_text(
        "models: {summarize: {timout_s: 5}}", encoding="utf-8"
    )

    with patch(f"mnv.cli.{handler}", return_value=0) as run:
        assert main(["--config", "invalid.yaml", *args]) == 1

    run.assert_not_called()
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.splitlines() == [
        "mnv: error: unknown key models.summarize.timout_s. Check the file selected by --config and retry."
    ]


@pytest.mark.parametrize(("owner", "collision"), [("judge", "answer"), ("answer", "judge")])
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("secret", ["[opaque-synthetic-credential", "SYNTHETIC_CREDENTIAL"])
def test_config_check_treats_effective_credential_as_opaque(tmp_path, owner, collision, reverse, secret):
    (tmp_path / "mnv.yaml").write_text(
        f"models: {{{owner}: {{type: openai, model: sample, base_url: local}}}}",
        encoding="utf-8",
    )
    name = f"MNV_MODELS__{collision.upper()}__API_KEY_ENV"
    references = [(f"MNV_MODELS__{owner.upper()}__API_KEY_ENV", f'"{name}"'), (name, secret)]
    result = _check(tmp_path, env=dict(reversed(references) if reverse else references))

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert f"{owner}: openai (env: {name})" in result.stdout.splitlines()
    assert f"{collision}: off" in result.stdout.splitlines()
    assert secret not in result.stdout


def test_config_check_redacts_oversized_numeric_credential(tmp_path):
    secret = "1" + "0" * 4500
    key = hex(10**4500)
    (tmp_path / "mnv.yaml").write_text(
        f"models:\n  answer:\n    api_key_env: TEST_KEY\n    ? {key}\n    : harmless\n",
        encoding="utf-8",
    )

    result = _check(tmp_path, env={"TEST_KEY": secret, "PYTHONINTMAXSTRDIGITS": "4300"})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: unknown key <redacted>. Check mnv.yaml and retry."]


def test_config_check_resolves_chained_credential_claims(tmp_path):
    answer = "MNV_MODELS__ANSWER__API_KEY_ENV"
    judge = "MNV_MODELS__JUDGE__API_KEY_ENV"
    classify = "MNV_MODELS__CLASSIFY__API_KEY_ENV"
    model = "type: openai, model: sample, base_url: local"
    (tmp_path / "mnv.yaml").write_text(
        f"models: {{answer: {{{model}}}, judge: {{{model}, api_key_env: {answer}}}, "
        f"classify: {{{model}, api_key_env: {answer}}}}}",
        encoding="utf-8",
    )
    secret = "synthetic credential with spaces"

    result = _check(tmp_path, env={answer: judge, judge: classify, classify: secret})

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert "answer: openai" in result.stdout.splitlines()
    assert f"judge: openai (env: {classify})" in result.stdout.splitlines()
    assert f"classify: openai (env: {answer})" in result.stdout.splitlines()
    assert secret not in result.stdout


@pytest.mark.parametrize("secret", ["-314159", "123456789"])
@pytest.mark.parametrize("digit", ["a", "b"])
def test_config_check_reports_oversized_key_with_unrelated_numeric_credential(tmp_path, secret, digit):
    key = "0x" + digit * 4000
    (tmp_path / "mnv.yaml").write_text(
        f"models:\n  answer:\n    api_key_env: TEST_KEY\n    ? {key}\n    : harmless\n",
        encoding="utf-8",
    )

    result = _check(tmp_path, env={"TEST_KEY": secret, "PYTHONINTMAXSTRDIGITS": "4300"})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [f"mnv: error: unknown key models.answer.{key}. Check mnv.yaml and retry."]


@pytest.mark.parametrize(
    ("arguments", "diagnostic"),
    [
        (["config", "check", SECRET], "mnv: error: unrecognized arguments: <redacted>. Check mnv config --help."),
        (["search", "billing", f"--help={SECRET}"], "mnv: error: argument -h/--help: ignored explicit argument <redacted>. Check mnv search --help."),
        (["semantic", "billing", "--layer", SECRET], "mnv: error: argument --layer: invalid choice: <redacted> (choose from 'utterance', 'segment', 'meeting', 'all'). Check mnv semantic --help."),
        (["serve", "--port", SECRET], "mnv: error: argument --port: invalid int value: <redacted>. Check mnv serve --help."),
        (["mcp", f"--help={SECRET}"], "mnv: error: argument -h/--help: ignored explicit argument <redacted>. Check mnv mcp --help."),
        ([f"--help={SECRET}", "--config", "selected.yaml", "config", "check"], "mnv: error: argument -h/--help: ignored explicit argument <redacted>. Check mnv --help."),
        (
            [f"--help={SECRET}", "--config", "--config=selected.yaml", "config", "check"],
            "mnv: error: argument -h/--help: ignored explicit argument <redacted>. Check mnv --help.",
        ),
        ([f"--help={SECRET}", "--config", "-1", "config", "check"], "mnv: error: argument -h/--help: ignored explicit argument <redacted>. Check mnv --help."),
    ],
)
def test_cli_rejects_credential_in_usage_errors_across_commands(tmp_path, arguments, diagnostic):
    config = "models: {answer: {api_key_env: TEST_KEY}}"
    (tmp_path / "mnv.yaml").write_text("{}", encoding="utf-8")
    (tmp_path / "selected.yaml").write_text(config, encoding="utf-8")
    (tmp_path / "-1").write_text(config, encoding="utf-8")
    options = [] if any(arg.startswith("--config") for arg in arguments) else ["--config", "selected.yaml"]

    result = subprocess.run(
        [str(Path(sys.executable).with_name("mnv")), *options, *arguments],
        cwd=tmp_path, env={"MNV_HOME": os.environ["MNV_HOME"], "TEST_KEY": SECRET}, capture_output=True, text=True, check=False,
    )

    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.splitlines()[-1] == diagnostic
    assert SECRET not in result.stderr


@pytest.mark.parametrize(
    "arguments",
    [
        ["index", SECRET],
        ["eval", "--file", f"{SECRET}.json"],
        ["semantic", "billing", "--store", SECRET],
        ["ingest", f"{SECRET}.txt"],
    ],
)
def test_cli_redacts_credential_in_command_errors(tmp_path, arguments):
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {api_key_env: TEST_KEY}}", encoding="utf-8"
    )
    if arguments[0] == "semantic":
        store = tmp_path / SECRET
        store.mkdir()
        (store / "layers.duckdb").write_bytes(b"not a DuckDB store")
    result = subprocess.run(
        [str(Path(sys.executable).with_name("mnv")), *arguments],
        cwd=tmp_path, env={"MNV_HOME": os.environ["MNV_HOME"], "TEST_KEY": SECRET}, capture_output=True, text=True, check=False,
    )

    assert result.returncode == 1
    assert result.stdout == ""
    diagnostic = {
        "index": "transcript file or directory not found: <redacted>. Check the input path and file permissions.",
        "eval": "cannot read <redacted>: No such file or directory. Check the evaluation files and options.",
        "semantic": "<redacted>. Check the store path and run mnv ingest.",
        "ingest": "transcript file or directory not found: <redacted>. Check the input path and file permissions.",
    }[arguments[0]]
    assert result.stderr.splitlines() == [f"mnv: error: {diagnostic}"]
    assert SECRET not in result.stderr


@pytest.mark.parametrize(
    ("key", "secret"),
    [
        (r"foo\nbar", "foo\nbar"),
        (r"foo\\nbar", "foo\nbar"),
        (r"foo\tbar", "foo\tbar"),
        (r"foo\\tbar", "foo\tbar"),
    ],
)
def test_config_check_redacts_multiline_credential_key(tmp_path, key, secret):
    (tmp_path / "mnv.yaml").write_text(
        f'models: {{answer: {{api_key_env: TEST_KEY, "{key}": harmless}}}}', encoding="utf-8"
    )
    result = _check(tmp_path, env={"TEST_KEY": secret})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: unknown key <redacted>. Check mnv.yaml and retry."]


def test_config_check_redacts_credential_spanning_success_summary_lines(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {type: openai, base_url: local, "
        "model: sample, api_key_env: TEST_KEY}}",
        encoding="utf-8",
    )

    result = _check(tmp_path, env={"TEST_KEY": "embed: hash\nsummarize: off"})

    assert result.returncode == 0
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "<redacted>",
        "answer: openai (env: TEST_KEY)",
        "judge: off",
        "classify: off",
        "translate: local",
    ]


def test_config_check_uses_marker_that_does_not_echo_credential(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        "models: {answer: {api_key_env: TEST_KEY, redacted: harmless}}", encoding="utf-8"
    )

    result = _check(tmp_path, env={"TEST_KEY": "redacted"})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: unknown key <hidden>. Check mnv.yaml and retry."]


def test_success_summary_marker_cannot_create_another_credential(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {type: openai, base_url: local, "
        "model: sample, api_key_env: TEST_KEY}, judge: {type: openai, base_url: local, "
        "model: sample, api_key_env: OTHER_KEY}}",
        encoding="utf-8",
    )
    first = "hash\nsummarize"
    second = "<redacted>: off\nanswer: openai (env: TEST_KEY)"

    result = _check(tmp_path, env={"TEST_KEY": first, "OTHER_KEY": second})

    assert result.returncode == 0
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "embed: <hidden>: off",
        "answer: openai (env: TEST_KEY)",
        "judge: openai (env: OTHER_KEY)",
        "classify: off",
        "translate: local",
    ]
    assert first not in result.stdout
    assert second not in result.stdout
