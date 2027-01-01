"""ONB-003: check each command at the public CLI boundary."""

import argparse
import ast
import importlib
import re
import sys
import warnings
from pathlib import Path
from types import SimpleNamespace

import pytest

from mnv import cli, demo, mcp_config

# Arguments, exit status, complete diagnostic text after the common prefix, traceback origin.
ERRORS = [
    (
        ["serve", "--port", "65536"],
        2,
        "--port must be between 0 and 65535. Check mnv serve --help.",
        "cli.py",
    ),
    (
        ["add", "missing.txt"],
        1,
        "missing.txt: not a regular file. Check the input path and file permissions.",
        "upload.py",
    ),
    (
        ["add", "blocked.txt"],
        1,
        "cannot read blocked.txt: read failed. Check the input path and file permissions.",
        "upload.py",
    ),
    (
        ["index", "missing"],
        1,
        "transcript file or directory not found: missing. Check the input path and file permissions.",
        "store.py",
    ),
    (
        ["ingest", "missing.txt"],
        1,
        "transcript file or directory not found: missing.txt. Check the input path and file permissions.",
        "store.py",
    ),
    (
        ["remove", "absent"],
        1,
        "meeting not found: absent. Check the meeting and configuration.",
        "remove.py",
    ),
    (
        ["rebuild"],
        1,
        "choose one store with --collection NAME or --store DIR",
        "rebuild.py",
    ),
    (
        ["search", "budget"],
        1,
        "collection team has no store at index/team/layers.duckdb; run mnv build first",
        "find.py",
    ),
    (["semantic", "budget"], 1, "semantic store missing; run mnv ingest first", "semantic.py"),
    (
        ["find", "budget"],
        1,
        "collection team has no store at index/team/layers.duckdb; run mnv build first",
        "find.py",
    ),
    (
        ["show", "absent", "--collection", "nope"],
        1,
        "unknown collection nope. Choose a collection listed in mnv.yaml.",
        "find.py",
    ),
    (
        ["build", "--collection", "nope"],
        1,
        "unknown collection nope. Choose a collection listed in mnv.yaml.",
        "build.py",
    ),
    (["sync"], 1, "no sources configured. Check the source settings and access.", "cli.py"),
    (["ask"], 2, "the following arguments are required: question. Check mnv ask --help.", "cli.py"),
    (
        ["config"],
        2,
        "the following arguments are required: config_command. Check mnv config --help.",
        "cli.py",
    ),
    (
        ["eval", "--limit", "bad"],
        2,
        "invalid evaluation arguments. Check mnv eval --help.",
        "cli.py",
    ),
    (
        ["mcp", "--store", "x", "--index-dir", "y"],
        2,
        "argument --index-dir: not allowed with argument --store. Check mnv mcp --help.",
        "cli.py",
    ),
    (
        ["enrich", "--dry-run", "--prune"],
        2,
        "argument --prune: not allowed with argument --dry-run. Check mnv enrich --help.",
        "cli.py",
    ),
    (["route", "--bad"], 2, "unrecognized arguments: --bad. Check mnv route --help.", "cli.py"),
    (
        ["review", "absent"],
        2,
        "give --collection NAME or --exclude with a meeting id. Check mnv review --help.",
        "cli.py",
    ),
    (["server", "--host", ""], 2, "--host must not be empty. Check mnv server --help.", "cli.py"),
    (
        ["users"],
        2,
        "the following arguments are required: operation. Check mnv users --help.",
        "cli.py",
    ),
    (
        ["teams"],
        2,
        "the following arguments are required: operation. Check mnv teams --help.",
        "cli.py",
    ),
    (
        ["grants"],
        2,
        "the following arguments are required: operation. Check mnv grants --help.",
        "cli.py",
    ),
    (
        ["keys"],
        2,
        "the following arguments are required: operation. Check mnv keys --help.",
        "cli.py",
    ),
    (["help"], 1, "invalid help arguments. Run mnv help --all.", "cli.py"),
    (["demo", "--unknown"], 1, "invalid demo arguments. Use mnv demo [--download].", "cli.py"),
    (
        ["mcp", "config", "--client", "synthetic-credential-marker"],
        1,
        "unknown client. Choose claude-desktop, claude-code, cursor, codex, vscode",
        "mcp_config.py",
    ),
    (
        ["mcp", "config", "--client", "cursor", "--config", "synthetic-credential-marker" * 20],
        1,
        "cannot access the configuration file. Check its path and permissions.",
        "mcp_config.py",
    ),
    (
        ["mcp", "--store", "config", "--index-dir", "x"],
        2,
        "argument --index-dir: not allowed with argument --store. Check mnv mcp --help.",
        "cli.py",
    ),
]


def test_every_registered_command_has_an_error_case():
    (action,) = (a for a in cli._parser()._actions if isinstance(a, argparse._SubParsersAction))
    assert {args[0] for args, *_ in ERRORS} | {"doctor"} == set(action.choices)


@pytest.fixture(autouse=True)
def offline_project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    monkeypatch.setenv("MNV_EMBEDDER", "hash")
    Path("mnv.yaml").write_text("models: {embed: {type: hash}}\ncollections: {team: {}}\n")


@pytest.fixture(params=[False, True], ids=["default", "debug"])
def debug(request):
    return request.param


@pytest.mark.parametrize("command", ["add", "ingest"])
@pytest.mark.parametrize("folder", [
    "index/.translations", "index/team/.translations", "outside/.translations", ".mnv/enrich-cache", ".mnv/cache",
])
def test_refuse_cache_file(command, folder, capsys):
    file = Path(folder) / "nested/notes.txt"
    file.parent.mkdir(parents=True)
    file.write_text("Anna: private notes\n")
    assert cli.main([command, str(file)]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "this folder belongs to mnv; move the file elsewhere\n"
    assert file.read_text() == "Anna: private notes\n"


def test_folder_ingest_skips_cache_files(capsys):
    cache = Path(".mnv/enrich-cache")
    cache.mkdir(parents=True)
    (cache / "notes.txt").write_text("Anna: private notes\n")
    assert cli.main(["ingest", str(cache)]) == 1
    assert not Path("index/layers.duckdb").exists()
    assert "no transcripts" in capsys.readouterr().err


@pytest.mark.parametrize("folder", ["index/team/.translations", ".mnv/enrich-cache"])
def test_folder_sync_skips_cache_files(folder, capsys):
    cache = Path(folder)
    cache.mkdir(parents=True)
    (cache / "notes.txt").write_text("Anna: private notes\n")
    Path("mnv.yaml").write_text(f"sources: {{team: {{type: folder, path: {folder}}}}}\n")
    assert cli.main(["sync"]) == 1
    assert "parsed" not in capsys.readouterr().out
    assert not Path(".mnv/cache/team").exists()


def run_error(capsys, args, debug, status):
    try:
        code = cli.main(["--debug", *args] if debug else args)
    except SystemExit as exc:
        code = exc.code
    assert code == status
    output = capsys.readouterr()
    assert output.out == ""
    return output.err


@pytest.mark.parametrize(("args", "status", "message", "origin"), ERRORS)
def test_error_table(capsys, monkeypatch, debug, args, status, message, origin):
    if args == ["add", "blocked.txt"]:
        Path("blocked.txt").write_text("Ada: Budget approved.")
        from mnv import upload

        read_bytes = upload.read_bytes

        def deny_read(path, limits):
            if path == Path("blocked.txt"):
                raise PermissionError("permission denied")
            return read_bytes(path, limits)

        monkeypatch.setattr(upload, "read_bytes", deny_read)

    stderr = run_error(capsys, args, debug, status)
    assert "synthetic-credential-marker" not in stderr
    expected = f"mnv: error: {message}\n"
    if debug:
        assert stderr.splitlines(keepends=True).count(expected) == 1
        assert "Traceback (most recent call last):" in stderr
        assert f'{origin}", line ' in stderr
    else:
        assert stderr == expected
        assert "Traceback" not in stderr


@pytest.mark.parametrize(("folder", "expected"), [("missing", "missing"), ("Check", "<redacted>")])
def test_index_collision(capsys, monkeypatch, debug, folder, expected):
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", "Check")
    lines = run_error(capsys, ["index", folder], debug, 1).splitlines()
    assert lines.pop() == f"mnv: error: transcript file or directory not found: {expected}. Check the input path and file permissions."
    if debug:
        assert lines.pop(0) == "Traceback (most recent call last):"
        assert lines.pop() == "StoreError"
        frames = ["_main", "_dispatch", "_run_index", "_ingest", "ingest", "_batch_sources", "_find_sources"]
        for line, name in zip(lines, frames, strict=True):
            assert re.fullmatch(rf'  File "[^"]+\.py", line \d+, in {name}', line)
            assert "Check" not in line
    else:
        assert lines == []


@pytest.mark.parametrize(("secret", "args", "status", "expected"), [
    ("mnv: error:", ["index", "mnv: error:"], 1,
     "transcript file or directory not found: <redacted>. Check the input path and file permissions."),
    ("folder", ["index", "folder/folder"], 1,
     "transcript file or directory not found: <redacted>. Check the input path and file permissions."),
    ("collection", ["show", "absent", "--collection", "collection"], 1,
     "unknown collection <redacted>. Choose a collection listed in mnv.yaml."),
    ("Check", ["route", "--Check"], 2,
     "unrecognized arguments: <redacted>. Check mnv route --help."),
    ("https://example.invalid/synthetic", ["serve", "--port", "https://example.invalid/synthetic"], 2,
     "argument --port: invalid int value: <redacted>. Check mnv serve --help."),
    ("private\nvalue", ["index", r"private\nvalue"], 1,
     "transcript file or directory not found: <redacted>. Check the input path and file permissions."),
    ("private\x1b", ["index", "private\x1b"], 1,
     "transcript file or directory not found: <redacted>. Check the input path and file permissions."),
    ("StoreError", ["index", "StoreError"], 1,
     "transcript file or directory not found: <redacted>. Check the input path and file permissions."),
])
def test_diagnostic_fields(capsys, monkeypatch, debug, secret, args, status, expected):
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", secret)
    lines = run_error(capsys, args, debug, status).splitlines()
    assert lines.pop() == "mnv: error: " + expected
    assert bool(lines) == debug
    for line in lines:
        if line in (
            "Traceback (most recent call last):", "StoreError", "ConfigError",
            "_UsageError", "ArgumentError", "ValueError",
        ):
            continue
        assert re.fullmatch(r'  File "[^"]+", line \d+, in [\w<>]+', line)
        assert secret not in line
        assert "\x1b" not in line


def test_doctor_error(capsys, debug):
    stderr = run_error(capsys, ["--config", "missing.yaml", "doctor"], debug, 1)
    lines = stderr.splitlines()
    assert lines.pop() == (
        "mnv: error: cannot read configuration file. Check the file selected by --config and retry."
    )
    assert bool(lines) == debug
    assert ("Traceback (most recent call last):" in lines) == debug


def test_route_provider_collision(capsys, monkeypatch, debug):
    from mnv.providers import OpenAIProvider

    monkeypatch.setenv("TEST_KEY", "request")
    Path("mnv.yaml").write_text(
        "sources: {team: {type: folder, path: src}}\n"
        "collections: {team: {description: Engineering}}\n"
        "models: {embed: {type: hash}, classify: {type: openai, model: tiny, "
        "api_key_env: TEST_KEY, base_url: 'https://example.invalid/v1', max_retries: 0}}"
    )
    Path("src").mkdir()
    Path("src/request.txt").write_text("Anna: hello")
    assert cli.main(["sync"]) == 0
    capsys.readouterr()
    monkeypatch.setattr(OpenAIProvider, "_send", lambda *args: (None, False))
    args = ["route", "--dry-run"]
    assert cli.main(["--debug", *args] if debug else args) == 1
    output = capsys.readouterr()
    assert "request" not in output.out
    lines = output.err.splitlines()
    assert lines.pop() == (
        "mnv: error: <redacted>: classify failed: classify chat/completions: request failed. "
        "Check the meeting and configuration."
    )
    assert bool(lines) == debug
    assert ("Traceback (most recent call last):" in lines) == debug
    assert all("request" not in line for line in lines)


def test_provider_explanation_collision(capsys, monkeypatch, debug, openai_transport):
    from mnv.providers import OpenAIProvider

    monkeypatch.setenv("TEST_KEY", "request")
    Path("mnv.yaml").write_text(
        "models: {answer: {type: openai, model: tiny, api_key_env: TEST_KEY, "
        "base_url: 'https://example.invalid/v1', max_retries: 0}}"
    )
    role = cli.load_config().models["answer"]

    def fail(*args, **kwargs):
        with OpenAIProvider("answer", role, transport=openai_transport().transport) as provider:
            monkeypatch.setattr(provider, "_send", lambda *args: (None, False))
            provider.post("chat/completions", {})

    monkeypatch.setattr("mnv.store.ingest", fail)
    lines = run_error(capsys, ["index", "missing"], debug, 1).splitlines()
    assert lines.pop() == (
        "mnv: error: answer chat/completions: request failed. Check the input path and file permissions."
    )
    assert bool(lines) == debug
    assert all("request" not in line for line in lines)


@pytest.mark.parametrize("command", ["add", "sync"])
def test_control_character_in_filename(capsys, monkeypatch, debug, command):
    name = "probe\tvalue.txt"
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", name)
    Path("mnv.yaml").write_text("sources: {team: {type: folder, path: src}}")
    Path("src").mkdir()
    Path("src", name).write_bytes(b"\xff")
    args = ["add", str(Path("src", name))] if command == "add" else ["sync"]
    assert cli.main(["--debug", *args] if debug else args) == 1
    output = capsys.readouterr()
    assert "<redacted>" in output.err
    assert ("Traceback" in output.err) == debug
    for line in (output.err + output.out).splitlines():
        assert name not in line and "probe value.txt" not in line


@pytest.mark.parametrize("command", ["add", "sync"])
def test_empty_transcript_collision(capsys, monkeypatch, debug, command):
    secret = "utterances"
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", secret)
    Path("mnv.yaml").write_text("sources: {team: {type: folder, path: src}}")
    Path("src").mkdir()
    path = Path("src", f"{secret}.txt")
    path.touch()
    args = ["add", str(path)] if command == "add" else ["sync"]
    assert cli.main(["--debug", *args] if debug else args) == 1
    output = capsys.readouterr()
    explanation = "transcript contains no utterances"
    if command == "add":
        expected = f"mnv: error: cannot read <redacted>: {explanation}. Check the input path and file permissions."
    else:
        expected = f"mnv: error: source team: <redacted>: {explanation}. Check the source file and retry."
    lines = output.err.splitlines()
    assert lines[-1] == expected
    assert ("Traceback" in output.err) == debug
    if not debug:
        assert lines == [expected]
    assert all(secret not in line for line in lines[:-1] + output.out.splitlines())


@pytest.mark.parametrize("command", ["add", "sync"])
@pytest.mark.parametrize(("suffix", "content", "explanation", "secret"), [
    ("txt", b"\xff", "cannot decode the file as UTF-8 or UTF-16", "cannot decode"),
    ("json", "{", "cannot read the file as Whisper JSON", "cannot read the file as Whisper JSON"),
    ("json", '{"segments":[null]}', "cannot read Whisper JSON: segment 0 is not an object", "is not an object"),
    ("json", '{"segments":[{}]}', "cannot read Whisper JSON: segment <redacted> has no text string", "0"),
    ("docx", "broken", "cannot read the file as DOCX", "cannot read the file as DOCX"),
    ("md", "---\ntitle: []\n---\n", "invalid Markdown front matter", "invalid Markdown front matter"),
    ("md", "---\ntitle: [\n---\n", "invalid Markdown front matter", "invalid Markdown front matter"),
])
def test_parse_collision(capsys, monkeypatch, debug, command, suffix, content, explanation, secret):
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", secret)
    reader = ", format: whisper" if suffix == "json" else ""
    if suffix == "md":
        reader = ", suffixes: [.md]"
    Path("mnv.yaml").write_text(f"sources: {{team: {{type: folder, path: src{reader}}}}}")
    Path("src").mkdir()
    path = Path("src", f"{secret}.{suffix}")
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content)
    if command == "add":
        args = ["add", str(path)]
        if suffix == "md":
            expected = (
                'mnv: error: <redacted>: not an accepted file (a name must not start with "." '
                "and its suffix must be one of .txt, .vtt, .srt, .json, .docx). "
                "Check the input path and file permissions."
            )
        else:
            if reader:
                args.extend(["--format", "whisper"])
            expected = f"mnv: error: cannot read <redacted>: {explanation}. Check the input path and file permissions."
    else:
        args = ["sync"]
        expected = f"mnv: error: source team: <redacted>: {explanation}. Check the source file and retry."
    assert cli.main(["--debug", *args] if debug else args) == 1
    output = capsys.readouterr()
    lines = output.err.splitlines()
    assert lines.pop() == expected
    assert output.out == ("" if command == "add" else "<redacted>\n")
    if debug:
        if command == "sync":
            assert lines.pop(0) == "CLI handling point (original exception unavailable)"
        assert lines.pop(0) == "Traceback (most recent call last):"
        assert lines.pop() == ("SourceError" if command == "add" else "RuntimeError")
        assert lines
        for line in lines:
            # A numeric secret can also match the source line number.
            frame = re.fullmatch(r'  File "([^"]+)", line (\d+|<redacted>), in (\w+)', line)
            assert frame
            if frame.group(2) == "<redacted>":
                assert secret == "0"
            assert all(secret not in field for field in frame.groups())
    else:
        assert lines == []


def test_provider_message_collision(capsys, monkeypatch, debug):
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", "Check")

    def fail(*args, **kwargs):
        raise cli.ProviderError("https://example.invalid/Check\nCheck")

    monkeypatch.setattr("mnv.store.ingest", fail)
    lines = run_error(capsys, ["index", "missing"], debug, 1).splitlines()
    assert lines.pop() == "mnv: error: <redacted>. Check the input path and file permissions."
    assert bool(lines) == debug
    assert all("Check" not in line and "example.invalid" not in line for line in lines)


@pytest.mark.parametrize("secret", ["File", "line", "in"])
def test_trace_fields(capsys, monkeypatch, debug, secret):
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", secret)

    def fail(*args, **kwargs):
        raise OSError("failure")

    fail.__code__ = fail.__code__.replace(co_filename=secret, co_name=secret)
    monkeypatch.setattr("mnv.store.ingest", fail)
    lines = run_error(capsys, ["index", "missing"], debug, 1).splitlines()
    expected = "mnv: error: failure. Check the input path and file permissions."
    if debug:
        assert lines[0] == "Traceback (most recent call last):"
        assert re.fullmatch(r'  File "<redacted>", line \d+, in <redacted>', lines[-3])
        assert lines[-2:] == ["OSError", expected]
        for line in lines[1:-3]:
            match = re.fullmatch(r'  File "([^"]*)", line \d+, in (.*)', line)
            assert match and all(secret not in value for value in match.groups())
    else:
        assert lines == [expected]


@pytest.mark.parametrize("secret", ["key", "syntheticLeak"])
def test_external_trace_type(capsys, monkeypatch, debug, secret):
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", secret)
    external = type(secret, (OSError,), {})

    def fail(*args, **kwargs):
        raise external("failure")

    monkeypatch.setattr("mnv.store.ingest", fail)
    stderr = run_error(capsys, ["index", "missing"], debug, 1)
    _assert_diagnostic(stderr, "failure. Check the input path and file permissions.", debug, secret)
    if debug:
        assert stderr.splitlines()[-2] == "<redacted>"


def test_debug_uses_global_parser_options(capsys):
    stderr = run_error(capsys, ["--help=bad", "--debug", "serve"], False, 2)
    assert "Traceback (most recent call last):" in stderr

    stderr = run_error(capsys, ["--deb", "serve", "--port", "65536"], False, 2)
    assert "Traceback (most recent call last):" in stderr
    assert stderr.endswith(
        "mnv: error: --port must be between 0 and 65535. Check mnv serve --help.\n"
    )

    stderr = run_error(capsys, ["serve", "--debug", "--port", "65536"], False, 2)
    assert stderr == "mnv: error: unrecognized arguments: --debug. Check mnv serve --help.\n"


def test_help_is_successful(capsys, debug):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--debug", "--help"] if debug else ["--help"])
    assert exc.value.code == 0
    output = capsys.readouterr()
    assert "--debug" in output.out
    assert output.err == ""


def test_multiple_missing_variables_have_separate_diagnostics(capsys, monkeypatch, debug):
    monkeypatch.delenv("ANSWER_ENV", raising=False)
    monkeypatch.delenv("JUDGE_ENV", raising=False)
    Path("mnv.yaml").write_text(
        "models:\n"
        "  answer: {type: openai, base_url: local, model: example, api_key_env: ANSWER_ENV}\n"
        "  judge: {type: openai, base_url: local, model: example, api_key_env: JUDGE_ENV}\n"
    )
    args = ["config", "check"]
    assert cli.main(["--debug", *args] if debug else args) == 1
    output = capsys.readouterr()
    assert "ANSWER_ENV" in output.out and "JUDGE_ENV" in output.out
    expected = [
        "mnv: error: models.answer requires environment variable ANSWER_ENV. Set it and retry.",
        "mnv: error: models.judge requires environment variable JUDGE_ENV. Set it and retry.",
    ]
    if debug:
        assert output.err.count("Traceback (most recent call last):") == 2
        assert output.err.count("CLI handling point") == 2
        assert [
            line for line in output.err.splitlines() if line.startswith("mnv: error:")
        ] == expected
    else:
        assert output.err == "\n".join(expected) + "\n"


def test_parse_failure_redacts_argument_from_explicit_config(capsys, monkeypatch, debug):
    secret = "synthetic-private\ncredential"
    monkeypatch.setenv("TEST_KEY", secret)
    Path("other.yaml").write_text("models: {answer: {api_key_env: TEST_KEY}}\n")
    stderr = run_error(capsys, ["--config", "other.yaml", "serve", "--port", secret], debug, 2)
    assert "synthetic-private" not in stderr
    assert "credential" not in stderr
    assert "mnv: error: argument --port: invalid int value: <redacted>. Check mnv serve --help.\n" in stderr
    assert ("Traceback" in stderr) == debug


def test_control_characters_cannot_forge_another_diagnostic(capsys, debug):
    stderr = run_error(capsys, ["add", "Traceback\nmnv: error: forged\x1b.txt"], debug, 1)
    assert sum(line.startswith("mnv: error:") for line in stderr.splitlines()) == 1
    assert "\x1b" not in stderr
    if not debug:
        assert len(stderr.splitlines()) == 1
        assert "Traceback" not in stderr


@pytest.mark.parametrize("owner", ["a", "b"])
def test_eval_hides_both_configs_on_parse_and_dispatch_errors(capsys, monkeypatch, debug, owner):
    secret = "synthetic-private\ncredential"
    monkeypatch.setenv("TEST_KEY", secret)
    for name in ("a", "b"):
        config = f"index_dir: {name}\n"
        if name == owner:
            config += "models: {answer: {api_key_env: TEST_KEY}}\n"
        Path(f"{name}.yaml").write_text(config)
    args = ["eval", "retrieval", "--compare", "a.yaml", "b.yaml", "--gold", secret]
    for options, status in [(["--limit", secret], 2), ([], 1)]:
        stderr = run_error(capsys, args + options, debug, status)
        assert "synthetic-private" not in stderr
        assert "credential" not in stderr
        assert stderr.count("mnv: error:") == 1
        assert ("Traceback" in stderr) == debug


def test_exception_chain_does_not_leak_credentials(capsys, monkeypatch, debug):
    secret = "synthetic-private\ncredential"
    monkeypatch.setenv("TEST_KEY", secret)
    Path("mnv.yaml").write_text("models: {answer: {api_key_env: TEST_KEY}}\n")

    def fail(*args, **kwargs):
        try:
            raise OSError(secret)
        except OSError as exc:
            raise OSError("cannot read file") from exc

    monkeypatch.setattr("mnv.store.ingest", fail)
    stderr = run_error(capsys, ["index", "missing"], debug, 1)
    assert "synthetic-private" not in stderr
    assert "credential" not in stderr
    assert stderr.count("mnv: error:") == 1
    assert ("Traceback" in stderr) == debug
    if debug:
        assert "in fail" in stderr


_PORT_CONFIG_ERROR = (
    "--port must be between 0 and 65535. Cannot load configuration. "
    "Check the file selected by --config. Check mnv serve --help."
)


@pytest.mark.parametrize(("args", "message"), [
    (
        ["config", "check"],
        "cannot read configuration file. Check the file selected by --config and retry.",
    ),
    (["serve", "--port", "65536"], _PORT_CONFIG_ERROR),
    (["serve", "--port", "private-input"], _PORT_CONFIG_ERROR),
    (
        ["serve", "--port"],
        (
            "--port needs a value. Cannot load configuration. "
            "Check the file selected by --config. Check mnv serve --help."
        ),
    ),
])
def test_missing_custom_config(capsys, debug, args, message):
    status = 1 if args[0] == "config" else 2
    stderr = run_error(capsys, ["--config", "private-path", *args], debug, status)
    assert stderr.splitlines()[-1] == f"mnv: error: {message}"
    assert stderr.count("mnv: error:") == 1
    assert "private-" not in stderr
    assert ("Traceback" in stderr) == debug
    if not debug:
        assert len(stderr.splitlines()) == 1


def test_custom_config_content(capsys, debug):
    path = Path("custom.yaml")
    args = ["--config", str(path)]
    path.write_text("[")
    stderr = run_error(capsys, [*args, "config", "check"], debug, 1)
    assert stderr.splitlines()[-1] == (
        "mnv: error: invalid configuration YAML at line 1, column 2. Check the file selected by --config and retry."
    )
    assert ("Traceback" in stderr) == debug
    path.write_text("collections: {other: {}}")
    stderr = run_error(capsys, [*args, "show", "absent", "--collection", "team"], debug, 1)
    assert stderr.splitlines()[-1] == (
        "mnv: error: unknown collection team. Choose a collection listed in the file selected by --config."
    )
    assert ("Traceback" in stderr) == debug


def test_trace_header_collision(capsys, monkeypatch):
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", "Traceback")
    stderr = run_error(capsys, ["serve", "--port", "Traceback"], True, 2)
    headers = "Traceback (most recent call last):"
    assert headers in stderr
    assert "Traceback" not in stderr.replace(headers, "")
    assert 'cli.py", line ' in stderr
    assert "_UsageError" in stderr
    assert stderr.endswith("mnv: error: argument --port: invalid int value: <redacted>. Check mnv serve --help.\n")


def test_misplaced_help_debug(capsys):
    stderr = run_error(capsys, ["help", "--debug"], False, 1)
    assert stderr == "mnv: error: invalid help arguments. Run mnv help --all.\n"


@pytest.mark.parametrize("arguments", [
    ["demo", "--unknown"],
    ["demo", "extra"],
    ["demo", "--d"],
    ["demo", "--debug"],
])
def test_demo_usage_error(arguments, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda _: pytest.fail("unexpected config read"))
    monkeypatch.setattr(demo, "run_demo", lambda **kwargs: pytest.fail("unexpected demo run"))
    assert cli.main(arguments) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "mnv: error: invalid demo arguments. Use mnv demo [--download].\n"


@pytest.mark.parametrize("args", [
    ["--deb", "demo", "--bad"],
    ["--deb", "mcp", "config", "--bad"],
    ["mcp", "config", "--bad", "--debug"],
])
def test_usage_error_debug_options(capsys, args):
    stderr = run_error(capsys, args, False, 1)
    assert "Traceback (most recent call last):" in stderr
    assert stderr.count("mnv: error:") == 1


def test_client_debug_after_option_terminator(capsys):
    stderr = run_error(capsys, ["mcp", "config", "--", "--debug"], False, 1)
    assert "Traceback" not in stderr
    assert stderr.count("mnv: error:") == 1


@pytest.mark.parametrize("args", [
    ["mcp", "config", "--client=synthetic-credential-marker", "--bad"],
    ["--bad", "mcp", "config", "--client", "synthetic-credential-marker"],
])
def test_client_parse_error_before_config_load(capsys, monkeypatch, debug, args):
    monkeypatch.setattr(cli, "load_config", lambda *a, **kw: pytest.fail("unexpected config read"))
    stderr = run_error(capsys, args, debug, 1)
    expected = (
        "mnv: error: invalid options. Use mnv mcp config --client NAME [--config FILE]. "
        "Choose claude-desktop, claude-code, cursor, codex, vscode\n"
    )
    assert stderr.startswith(expected)
    assert "synthetic-credential-marker" not in stderr
    if debug:
        assert "Traceback (most recent call last):" in stderr
    else:
        assert stderr == expected


# Inject failures at dispatch without reading a real store or contacting a provider.
# Each entry gives a command that reaches the producer and its independent repair.
_INPUT = "Check the input path and file permissions."
_STORE = "Check the store path and run mnv build."
_MEETING = "Check the meeting and configuration."
_EVAL = "Check the evaluation files and options."
_CONFIG = "Check mnv.yaml and retry."
_SYNC = "Check the source settings and access."
_CATALOG = "Check the catalog and identifiers."
_COMMANDS = {
    "admin_cli": (["teams", "list"], _CATALOG),
    "catalog": (["users", "list"], _CATALOG),
    "catalog_keys": (["keys", "list"], _CATALOG),
    "build": (["build"], _MEETING),
    "cli": (["sync"], _SYNC),
    "command_provider": (["route"], _MEETING),
    "docx_text": (["add", "notes.docx"], _INPUT),
    "ingest": (["add", "notes.txt"], _INPUT),
    "markdown": (["add", "notes.md"], _INPUT),
    "openai_embeddings": (["ingest", "notes"], _INPUT),
    "provider_json": (["route"], _MEETING),
    "providers": (["route"], _MEETING),
    "config": (["config", "check"], _CONFIG),
    "embeddings": (["ingest", "notes"], _INPUT),
    "enrich": (["enrich"], _MEETING),
    "enrich_store": (["enrich"], _MEETING),
    "eval": (["eval", "--file", "questions"], _EVAL),
    "find": (["find", "budget"], _STORE),
    "gdrive": (["sync"], _SYNC),
    "manifest": (["sync"], _SYNC),
    "remove": (["remove", "absent"], _MEETING),
    "rebuild": (["rebuild"], ""),
    "mcp_server": (["mcp"], _MEETING),
    "retrieval_eval": (["eval", "--file", "questions"], _EVAL),
    "review": (["review"], _MEETING),
    "role_chat": (["route"], _MEETING),
    "routing": (["route"], _MEETING),
    "semantic": (["semantic", "budget"], "Check the store path and run mnv ingest."),
    "show": (["show", "absent"], _STORE),
    "sources": (["sync"], _SYNC),
    "store": (["ingest", "notes"], _INPUT),
    "translation": (["ingest", "notes"], _INPUT),
    "local_translation": (["ingest", "notes"], _INPUT),
    "summary_eval": (["eval", "--file", "questions"], _EVAL),
    "upload": (["add", "notes.txt"], _INPUT),
}


_PARSER_INPUTS = {
    "query must not be blank": ["semantic", ""],
    "question must not be blank": ["ask", ""],
    "--speaker must not be blank": ["find", "notes", "--speaker", ""],
    "give --collection NAME or --exclude with a meeting id": ["review", "meeting"],
    "--collection and --exclude need a meeting id": ["review", "--exclude"],
    "--host must not be empty": ["serve", "--host", ""],
    "--port must be between 0 and 65535": ["serve", "--port", "65536"],
}


def _provider_reasons(tree):
    """Follow validation reasons into the final error after the correction attempt."""
    validate = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_validate")
    for node in ast.walk(validate):
        if not isinstance(node, ast.Return):
            continue
        reason = node.value.elts[1]
        if isinstance(reason, ast.Constant) and reason.value is None:
            continue
        if isinstance(reason, ast.JoinedStr):
            prefix, keyword, suffix = reason.values
            assert ast.unparse(keyword.value) == "keyword"
            text = prefix.value + "type" + suffix.value
        else:
            text = ast.literal_eval(reason)
        yield pytest.param("provider-detail", "ProviderError", text, id=f"provider_json:{node.lineno}")


def _parser_cases(tree):
    for condition in ast.walk(tree):
        if not isinstance(condition, ast.If):
            continue
        for statement in condition.body:
            if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
                continue
            call = statement.value
            if ast.unparse(call.func) != "parser.error":
                continue
            reason = ast.literal_eval(call.args[0])
            command = _PARSER_INPUTS[reason][0]
            if reason == "query must not be blank":
                command = condition.test.values[0].comparators[0].value
            text = f"{reason}. Check mnv {command} --help."
            yield pytest.param("usage", "_UsageError", text, id=f"cli:{call.lineno}")


def _provider_details(module, tree):
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or ast.unparse(node.targets[0]) != "detail":
            continue
        if not isinstance(node.value, ast.Call) or ast.unparse(node.value.func) != "Diagnostic":
            continue
        template = node.value.args[0]
        alternatives = (template.body, template.orelse) if isinstance(template, ast.IfExp) else (template,)
        for index, alternative in enumerate(alternatives):
            text = ast.literal_eval(alternative)
            if text != "{}\n{}":  # Combines an already collected exit detail with variable stderr.
                yield pytest.param(module, "ProviderError", text, id=f"{module}:{node.lineno}-{index}")


def _fixed_cases():
    """Collect the original raise sites, including nested provider factories."""
    root = Path(cli.__file__).parent
    for path in sorted(root.rglob("*.py")):
        module = path.stem
        tree = ast.parse(path.read_text())
        if module == "provider_json":
            yield from _provider_reasons(tree)
        if module == "cli":
            yield from _parser_cases(tree)
        if module in ("providers", "command_provider"):
            yield from _provider_details(module, tree)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Raise) or not isinstance(node.exc, ast.Call):
                continue
            call = node.exc
            kind = ast.unparse(call.func)
            if kind in ("self.error", "self._provider.error", "error"):
                kind = "ProviderError"
            if not call.args:
                continue
            message = call.args[-1]
            if not isinstance(message, ast.Call) or ast.unparse(message.func) != "Diagnostic":
                # Provider factories build these details before raising. The explicit
                # cases below cover both branches and the command exit detail.
                if module in ("command_provider", "providers") and kind == "ProviderError":
                    assert ast.unparse(message) in {"detail", "self._exit_detail(completed)"}
                elif module in _COMMANDS and kind in {
                    "BuildError", "CatalogError", "ConfigError", "DriveError", "EvalError",
                    "ManifestError", "ProviderError", "ReviewError",
                    "SearchError", "SourceError", "StoreError",
                }:
                    raise AssertionError(f"Unstructured diagnostic at {module}:{node.lineno}")
                continue
            template = message.args[0]
            if isinstance(template, ast.Constant):
                text = template.value
            elif isinstance(template, ast.IfExp):
                text = template.body.value
            elif isinstance(template, ast.Name) and template.id == "_EMBED_COMMAND_ERROR":
                text = "models.embed does not accept command"
            elif module == "embeddings":
                text = "Could not load minishlab/potion-base-8M"
            else:
                raise AssertionError(ast.unparse(template))
            if kind == "_ConfiguredLimit" or module == "mcp_server" and kind == "ValueError":
                continue  # Successful budget stop or mutually exclusive parser options.
            yield pytest.param(module, kind, text, id=f"{module}:{node.lineno}")


def _collision(text):
    words = re.findall(r"[A-Za-z]+", text)
    return max(words, key=len)


def _assert_diagnostic(stderr, expected, debug, secret):
    lines = stderr.splitlines(keepends=True)
    actual = lines.pop()
    fixed = f"mnv: error: {expected}\n"
    # Only tolerate replacement of a short collision in a known fixed span.
    # All variable fields in the expected line are already masked.
    if len(secret) < 8 and actual != fixed and secret in expected:
        marker = "<redacted>" if secret not in "<redacted>" else "<hidden>"
        pattern = f"(?:{re.escape(secret)}|{re.escape(marker)})"
        if re.fullmatch(pattern.join(map(re.escape, fixed.split(secret))), actual):
            warnings.warn("Short credential masked fixed diagnostic text", stacklevel=2)
            actual = fixed
    assert actual == fixed
    if not debug:
        assert not lines
        return
    if lines[0].startswith("CLI handling point"):
        assert lines.pop(0) == "CLI handling point (original exception unavailable)\n"
    assert lines[0] == "Traceback (most recent call last):\n"
    has_frame = False
    for line in lines:
        if line == "Traceback (most recent call last):\n":
            continue
        frame = re.fullmatch(r'  File "([^"]+)", line \d+, in (.+)\n', line)
        if frame:
            has_frame = True
            assert all(secret not in value for value in frame.groups())
        else:
            assert re.fullmatch(r"[\w<>]+\n", line)
            name = line.strip()
            if secret in name:
                # Built-in and application exception names are fixed trace labels.
                assert any(
                    isinstance(value, type) and issubclass(value, BaseException)
                    and value.__name__ == name
                    for module in (cli, argparse, sys.modules["builtins"])
                    for value in vars(module).values()
                )
    assert has_frame


@pytest.mark.parametrize("debug", [False, True])
def test_marker_collision(capsys, monkeypatch, debug):
    monkeypatch.setattr(cli, "_debug", SimpleNamespace(get=lambda: debug))
    message = cli.Diagnostic("source {} failed", "team")
    assert cli._command_error(message, {"team", "source <redacted>"}, "Check access.") == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err.splitlines()[-1] == "mnv: error: source <hidden> failed. Check access."


def test_trace_boundary_collision(capsys, monkeypatch):
    secret = 'File "synthetic.py'
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", secret)

    def fail(*args, **kwargs):
        raise OSError("failure")

    fail.__code__ = fail.__code__.replace(co_filename="synthetic.py")
    monkeypatch.setattr("mnv.store.ingest", fail)
    stderr = run_error(capsys, ["index", "missing"], True, 1)
    assert secret not in stderr
    assert 'File "<redacted>", line ' in stderr


@pytest.mark.parametrize("secret", ["source team", "team: needs", "e team", "team: n", "openrouter", "anthropic"])
@pytest.mark.parametrize("debug", [False, True])
def test_variable_diagnostic_collision(capsys, monkeypatch, debug, secret):
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", secret)
    if secret in {"openrouter", "anthropic"}:
        Path("mnv.yaml").write_text(f"models: {{embed: {{type: {secret}, model: example}}}}")
        args = ["config", "check"]
        expected = f"models.embed does not accept <redacted>. {_CONFIG}"
    else:
        monkeypatch.setitem(sys.modules, "google.auth.exceptions", None)
        monkeypatch.setenv("TEST_DRIVE_KEY", "missing.json")
        Path("mnv.yaml").write_text(
            "models: {embed: {type: hash}}\n"
            "sources: {team: {type: gdrive, folder_ids: [root], credentials_env: TEST_DRIVE_KEY}}\n"
        )
        args = ["sync"]
        expected = (
            "source <redacted>: needs the gdrive extra (uv sync --extra gdrive). "
            "Check the source settings and access."
        )
    stderr = run_error(capsys, args, debug, 1)
    assert secret not in stderr
    _assert_diagnostic(stderr, expected, debug, secret)


@pytest.mark.parametrize(("module", "kind", "template"), [
    pytest.param("drive", "DriveError", "needs the gdrive extra (uv sync --extra gdrive)", id="drive-extra"),
    pytest.param("drive", "DriveError", "probe", id="drive-control"),
    pytest.param("drive-name", "ConfigError", "gdrive", id="drive-name"),
    pytest.param("drive-injected", "DriveError", "gdrive", id="drive-source-collision"),
    pytest.param("drive-injected", "DriveError", "settings", id="drive-repair-collision"),
    pytest.param("drive-name", "ConfigError", "credentials", id="drive-long-name"),
    pytest.param("docx_text", "ValueError", "cannot read the file as DOCX", id="docx"),
    pytest.param("ingest", "ValueError", "transcript contains no utterances", id="empty"),
    pytest.param("ingest", "ValueError", "cannot read Whisper JSON: segment {} is not an object", id="segment"),
    pytest.param("ingest", "ValueError", "cannot read Whisper JSON: segment {} has no text string", id="text"),
    pytest.param("ingest", "ValueError", "cannot read Whisper JSON: segment {} has a speaker that is not a string", id="speaker"),
    pytest.param("store-command", "StoreError", "mnv ingest", id="rebuild-ingest"),
    pytest.param("store-command", "StoreError", "mnv build", id="rebuild-build"),
    pytest.param("mcp_config", "ValueError", "missing --client. Choose claude-desktop, claude-code, cursor, codex, vscode", id="missing-client"),
    pytest.param("mcp_config", "ValueError", "unknown client. Choose claude-desktop, claude-code, cursor, codex, vscode", id="unknown-client"),
    pytest.param("mcp_config", "ValueError", "configuration file not found. Create mnv.yaml or use --config FILE.", id="missing-config"),
    pytest.param("mcp_config", "ValueError", "mnv executable not found. Install mnv and run the installed command.", id="missing-executable"),
    pytest.param("config-role", "ConfigError", "answer", id="role-label"),
    pytest.param("config-role", "ConfigError", "provider", id="provider-label"),
    pytest.param("config-role", "ConfigError", "models", id="models-label"),
    pytest.param("config-role", "ConfigError", "type", id="type-label"),
    pytest.param("config-key", "ConfigError", "summarize", id="unknown-key-parent"),
    pytest.param("config-key", "ConfigError", "summarize.typo", id="unknown-key-crossing"),
    pytest.param("config-key", "ConfigError", "collections", id="collection-prefix"),
    pytest.param("config-key", "ConfigError", "collections.team", id="collection-crossing"),
    pytest.param("config-key", "ConfigError", "sources.", id="source-prefix"),
    pytest.param("config-key", "ConfigError", "team.typo", id="source-crossing"),
    pytest.param("mcp-store", "StoreError", "collection", id="mcp-collection"),
    pytest.param("drive-fetch", "DriveError", "credentials", id="drive-fetch"),
    pytest.param("drive-fetch", "DriveError", "key", id="short-drive-fetch"),
    pytest.param("drive-fetch", "DriveError", "download", id="drive-control-character"),
    pytest.param("usage", "ArgumentTypeError", "argument --limit: must be a whole number from 1 to 20. Check mnv semantic --help.", id="limit"),
    pytest.param("usage", "ArgumentTypeError", "argument --limit: must be a whole number from 1 to 50. Check mnv find --help.", id="find-limit"),
    pytest.param("usage", "ArgumentTypeError", "argument --from: must be a date YYYY-MM-DD. Check mnv find --help.", id="date"),
    pytest.param("usage", "ArgumentTypeError", "argument --format: must be one of docx, whisper, webvtt, srt, speaker-lines, paragraphs. Check mnv add --help.", id="format"),
    pytest.param("build-staging", "StoreError", "staging", id="staging-short"),
    pytest.param("providers", "ProviderError", "configuration", id="provider-configuration"),
    pytest.param("providers", "ProviderError", "chat/completions", id="provider-operation"),
    *_fixed_cases(),
])
def test_fixed_diagnostic(capsys, monkeypatch, debug, module, kind, template):
    from mnv.diagnostics import Diagnostic
    from mnv.providers import ProviderError

    secret = _collision(template) if re.search("[A-Za-z]", template) else "credentials"
    if module == "drive":
        secret = "gdrive" if template != "probe" else "probe"
    if module == "build-staging":
        secret = template
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "TEST_KEY")
    monkeypatch.setenv("TEST_KEY", secret)
    if module == "build-staging" or (
        module == "build" and template == "cannot save {}: cannot secure staging directory"
    ):
        from mnv import build

        Path("mnv.yaml").write_text(f"models: {{embed: {{type: hash}}}}\nindex_dir: {secret}\ncollections: {{team: {{}}}}\n")
        monkeypatch.setattr(build.sys, "platform", "darwin")
        monkeypatch.setattr(build.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(returncode=1))
        expected = (
            "cannot save <redacted>: cannot secure staging directory. "
            "Check the meeting and configuration."
        )
        _assert_diagnostic(run_error(capsys, ["build"], debug, 1), expected, debug, secret)
        return
    if module in ("drive", "drive-name", "drive-injected"):
        monkeypatch.setitem(sys.modules, "google.auth.exceptions", None)
        monkeypatch.setenv("TEST_DRIVE_KEY", "missing.json")
        name = secret if module == "drive-name" else "team"
        Path("mnv.yaml").write_text(
            "models: {embed: {type: hash}}\n"
            f"sources: {{{name}: {{type: gdrive, folder_ids: [root], credentials_env: TEST_DRIVE_KEY}}}}\n"
        )
        if module == "drive-name":
            expected = "invalid source name <redacted>. Check mnv.yaml and retry."
        else:
            expected = (
                "source team: needs the gdrive extra (uv sync --extra gdrive). "
                "Check the source settings and access."
            )
        if module == "drive-injected":
            # Configuration rejects matching source names. Exercise the later
            # boundary independently with a synthetic source after validation.
            from dataclasses import replace

            sync = cli.sync

            def with_matching_source(config, selected):
                source = replace(config.sources["team"], name=secret)
                return sync(replace(config, sources={secret: source}), selected)

            monkeypatch.setattr(cli, "sync", with_matching_source)
            expected = expected.replace("source team:", "source <redacted>:")
        _assert_diagnostic(run_error(capsys, ["sync"], debug, 1), expected, debug, secret)
        return

    if module == "store-command":
        from mnv.store import check_store_identity

        def old_store(*unused):
            check_store_identity({"format_version": "old"}, secret, None, None, command=template)

        monkeypatch.setattr(cli, "_dispatch", old_store)
        args = ["ingest", "notes"] if template == "mnv ingest" else ["build"]
        expected = f"unsupported layer store format old: delete <redacted> and rebuild it with {template}"
        if template == "mnv build":
            expected += ". " + _MEETING
        _assert_diagnostic(run_error(capsys, args, debug, 1), expected, debug, secret)
        return
    if module == "config" and template == "{} does not accept {}":
        Path("mnv.yaml").write_text("models: {embed: {type: openrouter, model: example}}")
        expected = f"models.embed does not accept openrouter. {_CONFIG}"
        _assert_diagnostic(run_error(capsys, ["config", "check"], debug, 1), expected, debug, secret)
        return
    if module == "provider-detail":
        from mnv import provider_json
        from mnv.command_provider import CommandProvider
        from mnv.providers import OpenAIProvider

        def invalid_reply(*unused):
            content, schema, options = {
                "reply could not be decoded as UTF-8": (b"\xff", {}, {}),
                "invalid JSON": ("{", {}, {}),
                "missing or invalid output field": ("{}", {}, {"output_field": secret}),
                "JSON Schema constraint (type) failed": ("{}", {"type": "array"}, {}),
                "JSON Schema validation failed": ("{}", {"not": {}}, {}),
                "JSON Schema validation exceeded the nesting limit": ("{}", {}, {}),
                "role check failed": ("{}", {}, {"check": lambda _: False}),
            }[template]
            if template.startswith("JSON Schema validation"):
                from jsonschema import Draft202012Validator, ValidationError

                def fail_validation(*args):
                    if "nesting" in template:
                        raise RecursionError
                    raise ValidationError(secret)

                monkeypatch.setattr(Draft202012Validator, "validate", fail_validation)
            if "output_field" in options:
                command = CommandProvider.__new__(CommandProvider)
                command.role = "classify"
                return provider_json.validated_json_reply(lambda *_: content, command.error, [], schema, **options)
            provider = OpenAIProvider.__new__(OpenAIProvider)
            provider.role = "classify"
            provider._key_name = "TEST_KEY"
            monkeypatch.setattr(provider_json, "request_json", lambda *_: content)
            provider_json.chat_json(provider, [], schema, **options)

        monkeypatch.setattr(cli, "_dispatch", invalid_reply)
        operation = "command" if template == "missing or invalid output field" else "chat/completions"
        expected = f"classify {operation}: invalid structured reply after one correction ({template}). {_MEETING}"
        _assert_diagnostic(run_error(capsys, ["route"], debug, 1), expected, debug, secret)
        return
    if module == "config-key":
        secret = template
        monkeypatch.setenv("TEST_KEY", secret)
        if secret.startswith("summarize"):
            document, path = "models: {summarize: {typo: true}}", "models.summarize.typo"
        elif secret.startswith("collections"):
            document, path = "collections: {team: {typo: true}}", "collections.team.typo"
        else:
            document, path = "sources: {team: {type: folder, typo: true}}", "sources.team.typo"
        Path("mnv.yaml").write_text(document)
        key = path if secret in ("summarize", "collections", "sources.") else "<redacted>"
        expected = f"unknown key {key}. Check mnv.yaml and retry."
        _assert_diagnostic(run_error(capsys, ["config", "check"], debug, 1), expected, debug, secret)
        return
    if module == "config-role":
        Path("mnv.yaml").write_text("models: {answer: {type: bad}}\n")
        expected = "models.answer.type has an invalid provider. Check mnv.yaml and retry."
        _assert_diagnostic(run_error(capsys, ["config", "check"], debug, 1), expected, debug, secret)
        return
    if module == "mcp-store":
        expected = "collection team has no store; run mnv build first"
        _assert_diagnostic(run_error(capsys, ["mcp"], debug, 1), expected, debug, secret)
        return
    if module == "drive-fetch":
        from mnv import gdrive

        Path("mnv.yaml").write_text(
            "models: {embed: {type: hash}}\n"
            "sources: {team: {type: gdrive, folder_ids: [root], credentials_env: TEST_DRIVE_KEY}}\n"
        )
        monkeypatch.setenv("TEST_DRIVE_KEY", "missing.json")
        item = gdrive.DriveFile("id", "notes.txt", "notes.txt", "text/plain", None, None)
        monkeypatch.setattr(gdrive, "open_drive", lambda path: object())
        monkeypatch.setattr(gdrive, "list_tree", lambda service, ids: gdrive.DriveListing([item]))

        def fail_fetch(*unused):
            raise gdrive.DriveError(Diagnostic("{}", f"https://example.invalid/{secret}/{secret}"))

        if secret == "download":
            def stream(*args):
                raise OSError("request\x1b[31m failed")

            files = SimpleNamespace(get_media=lambda **kwargs: object())
            monkeypatch.setattr(gdrive, "_stream", stream)
            monkeypatch.setattr(gdrive, "open_drive", lambda path: SimpleNamespace(files=lambda: files))
            monkeypatch.setattr(gdrive, "_call_errors", lambda: (OSError,))
            stdout = "error\tteam\tnotes.txt\trequest [31m failed\n"
            reason = "request [31m failed"
        else:
            monkeypatch.setattr(gdrive, "fetch", fail_fetch)
            stdout = "<redacted>\n"
            reason = "<redacted>"
        assert cli.main(["--debug", "sync"] if debug else ["sync"]) == 1
        output = capsys.readouterr()
        assert output.out == stdout
        expected = f"source team: notes.txt: {reason}. Check the source file and retry."
        _assert_diagnostic(output.err, expected, debug, secret)
        return
    if module == "usage":
        command = template.rsplit("Check mnv ", 1)[1].split()[0]
        args = [command, "notes"]
        if template.startswith("argument "):
            option = template.split()[1].rstrip(":")
            args.extend([option, f"bad-{secret}"])
        else:
            reason = template.split(". Check mnv ")[0]
            args = [command, *_PARSER_INPUTS[reason][1:]]
        _assert_diagnostic(run_error(capsys, args, debug, 2), template, debug, secret)
        return
    if module == "mcp_config":
        args = ["mcp", "config"]
        if template.startswith("unknown"):
            args.extend(["--client", secret])
        elif template.startswith("configuration"):
            args.extend(["--client", "cursor", "--config", "missing.yaml"])
        elif template.startswith("mnv"):
            args.extend(["--client", "cursor"])
            monkeypatch.setattr(mcp_config, "_launcher_path", lambda: (_ for _ in ()).throw(ValueError(template)))
        stderr = run_error(capsys, args, debug, 1)
        if debug:
            assert stderr.endswith(template + "\n")
            error, trace = stderr.split("Traceback (most recent call last):\n")
            assert error == "mnv: error: " + template + "\n"
            for line in trace.splitlines()[:-1]:
                assert secret not in line
        else:
            assert stderr == "mnv: error: " + template + "\n"
        return
    args, repair = _COMMANDS[module]
    field = f"prefix/{secret}/{secret}"
    marker = "<redacted>" if secret not in "<redacted>" else "<hidden>"
    values = [field] * template.count("{}")
    message = Diagnostic(template, *values)
    expected = template.format(*([marker] * len(values)))
    if kind == "ProviderError":
        if module == "command_provider":
            from mnv.command_provider import CommandProvider

            provider = CommandProvider.__new__(CommandProvider)
            provider.role = "classify"
            failure = provider.error(message)
            expected = "classify command: " + expected
        elif module in ("providers", "openai_embeddings", "provider_json"):
            from mnv.providers import OpenAIProvider

            provider = OpenAIProvider.__new__(OpenAIProvider)
            provider._key_name = "TEST_KEY"
            provider.role = "embed" if module == "openai_embeddings" else "classify"
            operation = "embeddings" if module == "openai_embeddings" else "chat/completions"
            if module == "providers":
                if template in ("configuration", "chat/completions"):
                    operation = secret = template
                    monkeypatch.setenv("TEST_KEY", secret)
                    message = Diagnostic("invalid response")
                    expected = "invalid response"
                elif template in ("expected an openai role", "invalid {}", "invalid base_url"):
                    operation = "configuration"
                elif template == "unsupported operation":
                    operation = "request"
            failure = provider.error(operation, message)
            expected = f"{provider.role} {operation}: {expected}"
        else:
            failure = ProviderError(message)
    elif kind == "ValueError":
        from mnv.sources import parse_error_reason

        failure = cli.SourceError(Diagnostic("cannot read {}: {}", field, parse_error_reason(ValueError(message))))
        args, repair = ["add", "notes.txt"], _INPUT
        expected = f"cannot read {marker}: {expected}"
    elif kind == "DriveError":
        from mnv.gdrive import DriveError

        failure = cli.SourceError(Diagnostic("source {}: {}", field, DriveError(message)))
        expected = f"source {marker}: {expected}"
    elif kind == "ModelLoadError":
        from mnv.embeddings import ModelLoadError

        failure = cli.StoreError(Diagnostic("{}", ModelLoadError(message)))
        repair = "Check the model cache and retry."
    else:
        failure = getattr(importlib.import_module(f"mnv.{module}"), kind)(message)
    if kind == "ConfigError":
        repair = _SYNC if expected.startswith(("unknown source ", "no sources ")) else _CONFIG
    if expected.startswith("unknown collection "):
        repair = "Choose a collection listed in mnv.yaml."
    if expected.startswith("Unknown embedder:"):
        repair = "Set MNV_EMBEDDER to a supported embedder."
    if expected == "a build is running":
        repair = "Wait for it to finish and retry."
    if expected.endswith(("run mnv ingest first", "run mnv ingest first.",
                          "run mnv build first", "run mnv ingest or mnv build first",
                          "with mnv build or mnv ingest", "and rebuild it with mnv ingest")):
        repair = ""
    if kind in ("StoreMismatch", "ModeMismatch"):
        repair = ""
        expected += ". To rebuild it with the configured settings, run mnv rebuild"
    if repair:
        expected = expected.rstrip(".") + ". " + repair

    def fail(*unused):
        raise failure from OSError(field)

    monkeypatch.setattr(cli, "_dispatch", fail)
    _assert_diagnostic(run_error(capsys, args, debug, 1), expected, debug, secret)
