"""The `index_dir`, `collections` and `routing.rules` configuration keys (D-04, D-05).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
(COL-001 configuration: collection names and routing rules).
"""

import re
from pathlib import Path

import pytest
import yaml

from mnv.cli import main
from mnv.config import CollectionConfig, ConfigError, RoutingRule, load_config

COLLECTIONS = {"eng": {"description": "Engineering work."}, "finance": {}}


def _load(tmp_path: Path, document: dict | str, environ: dict[str, str] | None = None):
    text = document if isinstance(document, str) else yaml.safe_dump(document)
    path = tmp_path / "mnv.yaml"
    path.write_text(text, encoding="utf-8")
    return load_config(path, environ={} if environ is None else environ)


def _with_rule(rule: dict) -> dict:
    """Three rules; the one under test is rule 2."""
    return {
        "collections": COLLECTIONS,
        "routing": {
            "rules": [
                {"folder": "eng/", "collection": "eng"},
                rule,
                {"source": "upload", "hold": True},
            ]
        },
    }


def test_collections_and_index_dir_load(tmp_path):
    config = _load(
        tmp_path,
        "collections:\n"
        "  eng: {description: Engineering work.}\n"
        "  finance: {}\n"
        "  ops: null\n",
    )

    assert config.collections == {
        "eng": CollectionConfig("eng", "Engineering work."),
        "finance": CollectionConfig("finance"),
        "ops": CollectionConfig("ops"),
    }
    assert config.collections["ops"].description is None
    assert config.index_dir == Path("index")
    assert config.routing.rules == ()
    assert config.routing.classify_threshold == 0.8
    assert _load(tmp_path, {"index_dir": "store/idx"}).index_dir == Path("store/idx")
    assert _load(tmp_path, {"routing": {"classify_threshold": 1}}).routing.classify_threshold == 1.0


@pytest.mark.parametrize(
    ("name", "accepted"),
    [
        ("Eng", False),
        ("-eng", False),
        ("en_g", False),
        ("a" * 64, False),
        # T-39-01: the name becomes a folder under index_dir.
        ("..", False),
        ("a/b", False),
        ("a.b", False),
        ("a" * 63, True),
        ("eng", False),  # equal to the credential value below
    ],
)
def test_collection_names_follow_the_col_001_pattern(tmp_path, name, accepted):
    document = {
        "sources": {
            "drive": {"type": "gdrive", "folder_ids": ["root"], "credentials_env": "TOKEN"}
        },
        "collections": {name: {}},
    }
    # Only for the credential case: TOKEN is declared and holds "eng", so that name is
    # a secret. Every other name is refused by the pattern alone.
    environ = {"TOKEN": "eng"} if name == "eng" else {}
    if name == "eng":
        assert list(_load(tmp_path, document).collections) == ["eng"]

    if accepted:
        assert list(_load(tmp_path, document, environ).collections) == [name]
        return
    with pytest.raises(ConfigError, match=r"^invalid collection name ") as caught:
        _load(tmp_path, document, environ)
    if name == "eng":
        assert "eng" not in str(caught.value)


def test_rules_load_in_order_with_compiled_name_patterns(tmp_path):
    config = _load(
        tmp_path,
        {
            "collections": COLLECTIONS,
            "routing": {
                "rules": [
                    {"folder": "eng/", "collection": "eng"},
                    {"source": "upload", "name": "weekly", "exclude": True},
                    {"name": "budget", "hold": True},
                ]
            },
        },
    )

    rules = config.routing.rules
    assert [(rule.number, rule.action, rule.collection) for rule in rules] == [
        (1, "collection", "eng"),
        (2, "exclude", None),
        (3, "hold", None),
    ]
    assert rules[0] == RoutingRule(1, "collection", "eng", folder="eng/")
    assert rules[1].source == "upload"
    assert rules[1].name.flags & re.IGNORECASE
    assert rules[1].name.search("WEEKLY sync.txt")
    assert not rules[2].name.search("WEEKLY sync.txt")


def test_participants_and_keywords_compile_ignoring_case(tmp_path):
    """COL-001 "Condition forms": participants and keywords are case-insensitive patterns."""
    config = _load(
        tmp_path,
        _with_rule({"participants": "^dana$", "keywords": "invoice", "collection": "eng"}),
    )

    rule = config.routing.rules[1]
    assert rule.participants.flags & re.IGNORECASE
    assert rule.keywords.flags & re.IGNORECASE
    assert rule.participants.search("DANA")
    assert rule.keywords.search("The INVOICE is late")


@pytest.mark.parametrize(
    ("rule", "message", "raw"),
    [
        ({"folder": "x/"}, "routing.rules[2] needs exactly one of collection, exclude, hold", None),
        (
            {"folder": "x/", "collection": "eng", "exclude": True},
            "routing.rules[2] needs exactly one of collection, exclude, hold",
            None,
        ),
        (
            {"folder": "x/", "collection": "eng", "speaker": "Anna"},
            "unknown key routing.rules[2].speaker",
            "Anna",
        ),
        (
            {"folder": "x/", "collection": "secret-team"},
            "routing.rules[2].collection names an unknown collection",
            "secret-team",
        ),
        ({"collection": "eng"}, "routing.rules[2] needs at least one condition", None),
        ({"folder": "x/", "exclude": False}, "routing.rules[2].exclude has an invalid value", None),
        ({"folder": "x/", "hold": "yes"}, "routing.rules[2].hold has an invalid value", "yes"),
        ({"folder": "", "collection": "eng"}, "routing.rules[2].folder has an invalid value", None),
        ({"name": "(", "collection": "eng"}, "routing.rules[2].name has an invalid value", "("),
        (
            {"participants": "(dana", "collection": "eng"},
            "routing.rules[2].participants has an invalid value",
            "(dana",
        ),
        (
            {"keywords": "[invoice", "collection": "eng"},
            "routing.rules[2].keywords has an invalid value",
            "[invoice",
        ),
        ({"keywords": "", "collection": "eng"}, "routing.rules[2].keywords has an invalid value", None),
    ],
)
def test_rule_errors_name_the_rule_number(tmp_path, rule, message, raw):
    with pytest.raises(ConfigError) as caught:
        _load(tmp_path, _with_rule(rule))

    text = str(caught.value)
    assert text == message
    assert "routing.rules[2]" in text
    if raw is not None:
        # D-05: a message names the key path, never the value or pattern.
        assert raw not in text


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("collections: []\n", "collections must be a mapping"),
        ("collections: {eng: [1]}\n", "collections.eng must be a mapping"),
        ("collections: {eng: {colour: blue}}\n", "unknown key collections.eng.colour"),
        (
            "collections: {eng: {description: ''}}\n",
            "collections.eng.description has an invalid value",
        ),
        ("routing: []\n", "routing must be a mapping"),
        ("routing: {order: first}\n", "unknown key routing.order"),
        ("routing: {rules: {}}\n", "routing.rules must be a list"),
        ("routing: {rules: [eng]}\n", "routing.rules[1] must be a mapping"),
        ("index_dir: ''\n", "index_dir has an invalid value"),
        *(
            (f"routing: {{classify_threshold: {value}}}\n",
             "routing.classify_threshold has an invalid value")
            for value in ("1.5", "-0.1", "true", "'0.8'", ".nan", ".inf", "null")
        ),
    ],
)
def test_collection_and_routing_shape_errors(tmp_path, text, message):
    with pytest.raises(ConfigError) as caught:
        _load(tmp_path, text)
    assert str(caught.value) == message


def test_bad_rule_is_one_error_line_on_build(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        yaml.safe_dump(
            {
                "collections": COLLECTIONS,
                "routing": {"rules": [{"folder": "x/", "collection": "eng", "hold": True}]},
            }
        ),
        encoding="utf-8",
    )

    code = main(["build"])

    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err.splitlines() == [
        "mnv: error: routing.rules[1] needs exactly one of collection, exclude, hold"
    ]
    assert not (tmp_path / "index").exists()


def test_unknown_collection_option_is_one_error_line(tmp_path, monkeypatch, capsys):
    """T-39-01: `--collection` must name a configured collection before any path is built."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(yaml.safe_dump({"collections": COLLECTIONS}), "utf-8")

    code = main(["build", "--collection", "../x"])

    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err.splitlines() == ["mnv: error: unknown collection ../x"]
    assert not (tmp_path / "index").exists()
    assert not (tmp_path / "x").exists()
