from pathlib import Path

import yaml

from mnv.config import ROLE_DEFAULTS, _providers, load_config, provider_fields
from mnv.embeddings import MODEL_ID, REVISION

ROOT = Path(__file__).resolve().parents[1]


def test_readme_configuration_table_matches_loader(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    defaults = load_config(environ={})
    expected = {("models", "Any"): "Built-in roles"}
    for role, declaration in defaults.models.items():
        expected[f"models.{role}", "Any"] = f"`{declaration.provider}`"
        expected[f"models.{role}.type", "Any"] = "Required"
        for provider in _providers(role):
            for name, description in provider_fields(role, provider).items():
                if description.default is not None:
                    default = f"`{description.default}`"
                else:
                    default = "Required" if description.required else "Optional"
                expected[f"models.{role}.{name}", f"`{provider}`"] = default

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
