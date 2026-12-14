"""README `## Collections and routing` runs as documented (D-19, ticket check 7).

COL-001 "First matching rule wins": the worked example is loaded from the README and run
through `mnv sync`, `mnv route --dry-run` and `mnv build`.

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
"""

import sqlite3
from contextlib import closing
from pathlib import Path

from mnv.cli import main
from mnv.config import load_config

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "eng/2026-11-03-design-review.txt": (
        "Anna: The design review covers the new cache.\n"
        "Ben: The vendor invoice for the load test is paid.\n"
    ),
    "sales/2026-11-04-vendor-call.txt": "Dana: The Invoice from the vendor is late again.\n",
    "sales/2026-11-05-standup.txt": "Fay: The demo for the client is ready.\n",
}


def _readme_section(title: str) -> str:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    return readme.partition(f"\n### {title}\n")[2].split("\n##", 1)[0]


def _write_example(directory: Path) -> Path:
    section = _readme_section("Routing example")
    block, end, _ = section.partition("\n```yaml\n")[2].partition("\n```")
    assert block and end, "README needs a fenced YAML block under ### Routing example"
    path = directory / "mnv.yaml"
    path.write_text(block + "\n", encoding="utf-8")
    return path


def test_readme_routing_example_loads(tmp_path):
    """The example loads, is complete and needs no environment variable."""
    config = load_config(_write_example(tmp_path), environ={})
    config.validate_complete()

    assert config.missing_environment({}) == []
    assert set(config.collections) == {"eng", "finance"}
    first, second = config.routing.rules
    assert (first.folder, first.collection) == ("eng/", "eng")
    assert second.keywords is not None and second.keywords.pattern == "invoice"
    assert second.collection == "finance"


def test_readme_routing_example_first_matching_rule_wins(tmp_path, monkeypatch, capsys):
    """COL-001 "First matching rule wins" with the README config, ticket check 1."""
    monkeypatch.chdir(tmp_path)
    _write_example(tmp_path)
    for name, text in FILES.items():
        path = tmp_path / "meetings" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    assert main(["sync"]) == 0
    capsys.readouterr()
    assert main(["route", "--dry-run"]) == 0
    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out.splitlines() == [
        "2026-11-03-design-review\teng\trule 1",
        "2026-11-04-vendor-call\tfinance\trule 2",
        "2026-11-05-standup\theld\tno rule matched",
    ]
    with closing(sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")) as conn:
        assert conn.execute("SELECT COUNT(*) FROM routing").fetchone() == (0,)

    assert main(["build"]) == 0
    assert (tmp_path / "index" / "eng" / "layers.duckdb").is_file()
    assert (tmp_path / "index" / "finance" / "layers.duckdb").is_file()


def test_readme_backup_section_names_the_folders():
    """D-19: back up the config and `<data_dir>`; the index can be rebuilt."""
    section = _readme_section("What to back up")

    for phrase in (
        "configuration file",
        ".mnv",
        "manifest",
        "person decisions",
        "cache",
        "mnv add",
        "index",
        "mnv build",
    ):
        assert phrase in section, phrase


def test_readme_says_a_removed_collection_keeps_its_store():
    """COL-006 (WR-04): the folder of a removed collection is ignored, not emptied, so the
    README must not let "held and excluded files are never stored" stand without it."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.partition("\n## Collections and routing\n")[2].split("\n### ", 1)[0]

    for phrase in ("remove a collection", "warning", "keeps its meetings", "delete the folder"):
        assert phrase in section, phrase
