import asyncio
import json
import runpy
import shlex
import sys
from functools import partial
from pathlib import Path

import httpx
import httpx2
import mcp
import uvicorn
import yaml

from mnv import openai_embeddings
from mnv.cli import main
from mnv.config import (
    CLASSIFY_THRESHOLD_DEFAULT,
    DATA_DIR_DEFAULT,
    DUPLICATE_KEYS,
    ENRICH_KEYS,
    INDEX_DIR_DEFAULT,
    LAYER_FIELDS,
    ROLE_DEFAULTS,
    RULE_ACTIONS,
    RULE_CONDITIONS,
    SOURCE_COMMON_FIELDS,
    SOURCE_TYPE_FIELDS,
    DuplicateSettings,
    RoutingConfig,
    _providers,
    load_config,
    provider_fields,
)
from mnv.embeddings import MODEL_ID, REVISION
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.provider_json import chat_json
from mnv.providers import OpenAIProvider

ROOT = Path(__file__).resolve().parents[1]


def _documented_default(description):
    if isinstance(description.default, tuple):
        return f"`[{', '.join(description.default)}]`"
    if description.default is not None:
        return f"`{description.default}`"
    return "Required" if description.required else "Optional"


def test_readme_configuration_table_matches_loader(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    defaults = load_config(environ={})
    expected = {("models", "Any"): "Built-in roles"}
    expected["language.mode", "Any"] = f"`{defaults.language_mode}`"
    for role, declaration in defaults.models.items():
        expected[f"models.{role}", "Any"] = f"`{declaration.provider}`"
        expected[f"models.{role}.type", "Any"] = "Required"
        for provider in _providers(role):
            for name, description in provider_fields(role, provider).items():
                expected[f"models.{role}.{name}", f"`{provider}`"] = _documented_default(description)
    expected["data_dir", "Any"] = f"`{DATA_DIR_DEFAULT}`"
    expected["sources", "Any"] = "No sources"
    expected["sources.<name>.type", "Any"] = "Required"
    for name, description in SOURCE_COMMON_FIELDS.items():
        expected[f"sources.<name>.{name}", "Any"] = _documented_default(description)
    for source_type, fields in SOURCE_TYPE_FIELDS.items():
        for name, description in fields.items():
            expected[f"sources.<name>.{name}", f"`{source_type}`"] = _documented_default(description)
    for name, description in LAYER_FIELDS.items():
        expected[f"layers.{name}", "Any"] = _documented_default(description)

    # CFG-001 (D-10): this milestone's keys, with defaults read from the loader.
    assert defaults.index_dir.as_posix() == INDEX_DIR_DEFAULT
    expected["index_dir", "Any"] = f"`{defaults.index_dir.as_posix()}`"
    assert defaults.collections == {}
    expected["collections", "Any"] = "No collections"
    expected["collections.<name>.description", "Any"] = "Optional"
    assert defaults.routing == RoutingConfig()
    assert defaults.routing.rules == ()
    expected["routing.rules", "Any"] = "No rules"
    for name in RULE_CONDITIONS:
        expected[f"routing.rules[].{name}", "Any"] = "At least one condition"
    for name in RULE_ACTIONS:
        expected[f"routing.rules[].{name}", "Any"] = "Exactly one action"
    assert defaults.routing.classify_threshold == CLASSIFY_THRESHOLD_DEFAULT
    expected["routing.classify_threshold", "Any"] = f"`{defaults.routing.classify_threshold}`"
    duplicates = DuplicateSettings()
    assert defaults.duplicates == duplicates
    for name in DUPLICATE_KEYS:
        value = getattr(duplicates, name)
        expected[f"duplicates.{name}", "Any"] = (
            f"`[{', '.join(value)}]`" if isinstance(value, tuple) else f"`{value}`"
        )

    for name in ENRICH_KEYS:
        assert getattr(defaults.enrich, name) is None
        expected[f"enrich.{name}", "Any"] = "Unlimited (`null`)"

    for name, value in vars(defaults.search).items():
        expected[f"search.{name}", "Any"] = f"`{value}`"
    for name, value in vars(defaults.answer).items():
        default = "off" if value is None or value is False else value
        expected[f"answer.{name}", "Any"] = f"`{default}`"

    expected["answer.rerank", "Any"] += " (modes: `off`, `classify`, `local`)"

    for name in ("allowed_hosts", "allowed_origins"):
        values = getattr(defaults.server, name)
        expected[f"server.{name}", "Any"] = f"`[{', '.join(values)}]`"
    expected["audit.log_queries", "Any"] = f"`{str(defaults.audit.log_queries).lower()}`"
    for name in ("max_file_mb", "max_unpacked_mb", "max_json_depth", "max_line_chars", "max_results", "max_response_chars", "timeout_s", "requests_per_minute"):
        value = getattr(defaults.limits, name)
        expected[f"limits.{name}", "Any"] = "Unlimited (`null`)" if value is None else f"`{value}`"

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.partition("\n## Configuration\n")[2].split("\n## ", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith("|")][2:]
    scopes = {
        "All": tuple(ROLE_DEFAULTS),
        "Chat": tuple(role for role in ROLE_DEFAULTS if role != "embed"),
        "Embed": ("embed",),
    }
    documented = {}
    for row in rows:
        path, scope, provider, default = (cell.strip() for cell in row.strip("|").split("|"))
        path = path.strip("`")
        paths = [path.replace("<role>", role) for role in scopes[scope]] if scope != "—" else [path]
        for concrete_path in paths:
            key = (concrete_path, provider)
            assert key not in documented, f"Duplicate configuration table entry: {key}"
            documented[key] = default

    assert documented == expected


def test_language_mode_documentation():
    section = (ROOT / "README.md").read_text().partition("## Translate meetings at ingest")[2]
    section = section.split("\n## ", 1)[0]
    assert "language.mode: english` by default" in section
    assert "language.mode: multilingual" in section
    assert "Move the old store aside" in section
    assert "uv sync --extra translate" in section
    assert "634 MB" in section and "Apple silicon" in section
    report = json.loads((ROOT / "bench/results/translation/big.json").read_text())
    assert f"{report['download_bytes'] / 1e6:.0f} MB" in section


def test_readme_english_question_search():
    section = (ROOT / "README.md").read_text().partition("### Questions in English mode")[2]
    section = section.split("\n## ", 1)[0]
    assert "one- or two-word questions" in section
    assert "English-only store" in section
    assert "mnv find --json" in section and "mnv serve" in section
    assert "not translated" in section


def test_readme_answer_workflow():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.partition("\n## Ask a question\n")[2].split("\n## ", 1)[0]
    assert "The support model must cover the languages of your transcripts." in section
    assert "mnv ask" in section and "POST /api/ask" in section
    from mnv.rerank import MODEL_ID

    assert "English-only" in section and MODEL_ID in section
    assert "uv sync --extra rerank" in section and "answer.rerank: local" in section
    assert "support_check: on" in section and "rerank: classify" in section


def test_contributor_guidance_covers_offline_models():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    for guidance in (
        "Model providers are optional",
        "the core runs offline with local embedders",
        f"`{MODEL_ID}` at revision `{REVISION}`",
        "from Hugging Face on first real use",
        "Tests and CI never call a network model or download model weights",
        "deterministic `hash` embedder",
        "`uv run pytest -m model`",
        "cached weights only",
    ):
        assert guidance in agents


def test_openspec_context_covers_offline_models():
    config = yaml.safe_load((ROOT / "openspec/config.yaml").read_text(encoding="utf-8"))
    context = " ".join(config["context"].lower().split())
    for guidance in (
        "model providers are optional",
        "the core runs offline with local embedders",
        "tests and ci never call a network model or download model weights",
        "deterministic hash embedder",
        "tests marked model run only by explicit selection",
        "read cached weights only",
    ):
        assert guidance in context


def _readme_example_section(title):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    level = "##" if title == "Connect a local MCP client" else "###"
    return readme.partition(f"\n{level} {title}\n")[2].split("\n##", 1)[0]


def _load_readme_example(title, directory, environ):
    section = _readme_example_section(title)
    block, end, _ = section.partition("\n```yaml\n")[2].partition("\n```")
    assert block and end, f"README needs a fenced YAML example for {title}"
    path = directory / "mnv.yaml"
    path.write_text(block + "\n", encoding="utf-8")
    config = load_config(path, environ=environ)
    config.validate_complete()
    assert config.missing_environment(environ) == []
    return config


def _exercise_provider_example(
    config, openai_transport, monkeypatch, *, base_url, chat_model, embed_model, authorization,
    format_type,
):
    text = "Команда погодила наступні кроки."
    messages = [{"role": "user", "content": f"Summarize: {text}"}]
    schema = {
        "type": "object",
        "properties": {"summary": {"type": "string"}},
        "required": ["summary"],
        "additionalProperties": False,
    }
    vector = {"data": [{"index": 0, "embedding": [3.0, 4.0]}]}
    replies = iter((
        {"choices": [{"message": {"content": text}}]},
        {"choices": [{"message": {"content": '{"summary":"Done"}'}}]},
        vector,
        vector,
    ))

    def respond(request):
        assert str(request.url) in {f"{base_url}/chat/completions", f"{base_url}/embeddings"}
        authorization_matches = request.headers.get("Authorization") == authorization
        assert authorization_matches, "unexpected Authorization header"
        return httpx.Response(200, json=next(replies))

    fake = openai_transport(respond, respond, respond, respond)
    provider = partial(OpenAIProvider, transport=fake.transport)
    monkeypatch.setattr(openai_embeddings, "OpenAIProvider", provider)
    with provider("summarize", config.models["summarize"]) as chat:
        assert chat.chat(messages) == text
        assert chat_json(chat, messages, schema) == {"summary": "Done"}
    embedder = OpenAIEmbedder(config.models["embed"])
    try:
        assert embedder.embed([text]).shape == (1, 2)
    finally:
        embedder.close()

    plain, structured, probe, embedding = fake.requests
    assert [call["path"] for call in fake.requests] == [
        "/v1/chat/completions", "/v1/chat/completions", "/v1/embeddings", "/v1/embeddings",
    ]
    assert [call["body"]["model"] for call in fake.requests] == [
        chat_model, chat_model, embed_model, embed_model,
    ]
    assert plain["body"]["messages"] == messages
    assert "response_format" not in plain["body"]
    if format_type is None:
        assert "response_format" not in structured["body"]
        assert "matching this schema" in structured["body"]["messages"][-1]["content"]
    else:
        assert structured["body"]["response_format"]["type"] == format_type
    assert probe["body"]["input"] == ["dimension probe"]
    assert embedding["body"]["input"] == [text]
    assert embedding["body"]["encoding_format"] == "float"


def test_local_ollama_readme_example(tmp_path, openai_transport, monkeypatch):
    config = _load_readme_example("Local Ollama", tmp_path, environ={})
    _exercise_provider_example(
        config, openai_transport, monkeypatch,
        base_url="http://127.0.0.1:11434/v1", chat_model="qwen2.5:3b", embed_model="bge-m3",
        authorization=None, format_type=None,
    )


def test_hosted_openai_readme_example(tmp_path, openai_transport, monkeypatch):
    environ = {"OPENAI_API_KEY": "synthetic-readme-credential"}
    monkeypatch.setenv("OPENAI_API_KEY", environ["OPENAI_API_KEY"])
    config = _load_readme_example("Hosted OpenAI", tmp_path, environ)
    _exercise_provider_example(
        config, openai_transport, monkeypatch,
        base_url="https://api.openai.com/v1",
        chat_model="gpt-5.4-mini", embed_model="text-embedding-3-small",
        authorization=f"Bearer {environ['OPENAI_API_KEY']}", format_type="json_schema",
    )


def test_codex_command_readme_example(tmp_path):
    config = _load_readme_example("Codex CLI", tmp_path, environ={})
    role = config.models["classify"]
    assert role.provider == "command"
    assert role.options == {
        "argv": ["codex", "exec", "--output-schema", "{schema_file}", "-o", "{out_file}", "-"],
        "timeout_s": 600,
        "max_concurrency": 1,
    }
    assert "Install the Codex CLI" in _readme_example_section("Codex CLI")


def test_claude_command_readme_example(tmp_path):
    config = _load_readme_example("Claude CLI", tmp_path, environ={})
    role = config.models["classify"]
    assert role.provider == "command"
    assert role.options == {
        "argv": ["claude", "-p", "--output-format", "json", "--json-schema", "{schema}"],
        "timeout_s": 600,
        "max_concurrency": 1,
        "output_field": "structured_output",
    }
    assert "Install the Claude CLI" in _readme_example_section("Claude CLI")


def test_command_launcher_readme_documents_timeout_ownership():
    section = _readme_example_section("Timeout cleanup for command launchers")
    for phrase in (
        "pass `MNV_COMMAND_INVOCATION_ID` unchanged to every worker",
        "replaces the child environment", "allowlist",
        "detaches into a separate session", "reparented", "loses the marker",
        "timeout cleanup can no longer identify it",
    ):
        assert phrase in section


def test_readme_meeting_text_privacy_covers_every_role():
    section = _readme_example_section("Where meeting text goes")
    assert "receives the meeting text it processes" in section
    for role in ROLE_DEFAULTS:
        assert f"`{role}`" in section
    assert "point every enabled role that uses a server at a local server" in section


def _example_block(title, language):
    section = _readme_example_section(title)
    block, end, _ = section.partition(f"\n```{language}\n")[2].partition("\n```")
    assert block and end
    return block


def test_readme_stdio_client(tmp_path, monkeypatch, offline_network):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "meeting.txt").write_text("We shipped the status page.")
    (tmp_path / "mnv.yaml").write_text("models: {embed: {type: hash}}")
    assert main(["ingest", "data", "--store", "index"]) == 0
    settings = json.loads(_example_block("Connect a local MCP client", "json"))
    monkeypatch.setenv("PATH", str(Path(sys.executable).parent), prepend=":")
    params = mcp.StdioServerParameters(**settings, cwd=tmp_path)

    async def describe():
        async with mcp.Client(params) as client:
            return await client.call_tool("describe", {})

    result = asyncio.run(describe())
    assert not result.is_error
    assert "schema" in json.loads(result.content[0].text)


def test_readme_shared_client(tmp_path, monkeypatch, capsys, offline_network):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "collections: {board: {}, notes: {}, incidents: {}, handbook: {}}\n"
    )
    assert main(["build"]) == 0
    capsys.readouterr()
    for command in _example_block("Grant read access", "bash").splitlines():
        executable, *args = shlex.split(command)
        assert executable == "mnv"
        assert main(args) == 0
    keys = capsys.readouterr().out.splitlines()
    assert len(keys) == 2
    monkeypatch.setenv("MEETING_API_KEY", keys[-1])
    listener = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, **options: listener.update(app=app, **options))
    assert main(shlex.split(_example_block("Connect over HTTP", "bash"))[1:]) == 0
    assert (listener["host"], listener["port"]) == ("127.0.0.1", 8765)
    app = listener["app"]
    client = httpx2.AsyncClient
    monkeypatch.setattr(
        httpx2, "AsyncClient", partial(client, transport=httpx2.ASGITransport(app=app))
    )
    example = tmp_path / "client.py"
    example.write_text(_example_block("Connect over HTTP", "python"))
    namespace = runpy.run_path(str(example))

    async def read_collections():
        async with app.router.lifespan_context(app):
            return await namespace["describe"]()

    result = asyncio.run(read_collections())
    assert {item["name"] for item in result["collections"]} == {"notes", "incidents", "handbook"}
    capsys.readouterr()
    assert main(["keys", "list"]) == 0
    key_id = str(json.loads(capsys.readouterr().out)[-1]["id"])
    revoke = shlex.split(_example_block("Revoke a key", "bash").replace("KEY_ID", key_id))
    assert main(revoke[1:]) == 0


def test_readme_refresh_units(tmp_path, monkeypatch, offline_network):
    monkeypatch.chdir(tmp_path)
    config = tmp_path / "mnv.yaml"
    (tmp_path / "meetings").mkdir()
    config.write_text("""
models:
  embed: {type: hash}
  summarize: {type: command, argv: [false-command, "{prompt}"]}
sources:
  local: {type: folder, path: meetings}
collections: {notes: {}}
""")
    section = _readme_example_section("Refresh the index with systemd")
    service, timer = [part.partition("\n```")[0] for part in section.split("\n```ini\n")[1:]]
    assert "Type=oneshot" in service
    assert "Unit=mnv-refresh.service" in timer and "OnCalendar=" in timer
    commands = [
        line.removeprefix("ExecStart=") for line in service.splitlines()
        if line.startswith("ExecStart=")
    ]
    assert [command.split()[-1] for command in commands] == ["sync", "build", "enrich"]
    for command in commands:
        executable, option, path, operation = shlex.split(command)
        assert Path(executable).name == "mnv"
        assert Path(path).name == config.name
        assert main([option, str(config), operation]) == 0


def test_readme_proxy_settings(tmp_path):
    title = "Terminate TLS at a reverse proxy"
    config = _load_readme_example(title, tmp_path, environ={})
    proxy = _example_block(title, "nginx")
    assert config.server.allowed_hosts == (proxy.split("server_name ")[1].split(";")[0],)
    assert config.server.allowed_origins == ("https://client.example",)
    assert "proxy_pass http://127.0.0.1:8765;" in proxy
    assert "location = /mcp" in proxy
    for zone in ("notes_client", "notes_server"):
        assert f"zone={zone}:" in proxy
        assert f"limit_req zone={zone} " in proxy
    assert "limit_req_status 429;" in proxy


def test_routing_example_opts_into_markdown(tmp_path):
    config = _load_readme_example("Routing example", tmp_path, environ={})
    assert ".md" in config.sources["team"].suffixes
