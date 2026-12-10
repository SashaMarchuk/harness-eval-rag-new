import importlib.util
import json
import sys

import yaml

from mnv.config import load_config

MESSAGES = [
    {"role": "system", "content": "Summarize the discussion."},
    {"role": "user", "content": "Рішення про реліз."},
]
SCHEMA = {
    "type": "object",
    "required": ["summary"],
    "properties": {"summary": {"type": "string"}},
}


def _load_models(tmp_path, **models):
    path = tmp_path / "models.yaml"
    path.write_text(yaml.safe_dump({"models": models}), encoding="utf-8")
    return load_config(path, environ={})


def test_configured_summarize_writes_prompt_and_reads_output_file(tmp_path):
    script = tmp_path / "summarize.py"
    capture = tmp_path / "request.txt"
    script.write_text(
        """
import json
import sys
from pathlib import Path

capture, schema, output = map(Path, sys.argv[1:])
capture.write_bytes(sys.stdin.buffer.read())
assert json.loads(schema.read_text(encoding='utf-8'))['required'] == ['summary']
output.write_text(json.dumps({'summary': 'Release approved.'}), encoding='utf-8')
print('unrelated output')
""",
        encoding="utf-8",
    )
    config = _load_models(tmp_path, summarize={
        "type": "command",
        "argv": [sys.executable, str(script), str(capture), "{schema_file}", "{out_file}"],
    })

    assert importlib.util.find_spec("mnv.role_chat") is not None, "configured chat API is missing"
    from mnv.role_chat import chat_role_json

    assert chat_role_json(config, "summarize", MESSAGES, SCHEMA) == {"summary": "Release approved."}
    prompt = capture.read_text(encoding="utf-8")
    assert 0 <= prompt.find(MESSAGES[0]["content"]) < prompt.find(MESSAGES[1]["content"])
    assert json.dumps(SCHEMA) not in prompt
