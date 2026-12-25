import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, wait
from decimal import Decimal
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import httpx
import pytest
import yaml

from mnv.command_provider import CommandProvider
from mnv.config import RoleConfig, load_config
from mnv.providers import ProviderError
from mnv.read_budget import read_budget
from mnv.role_chat import chat_role_json

MESSAGES = [
    {"role": "system", "content": "Summarize the discussion."},
    {"role": "user", "content": "Рішення про реліз."},
]
SCHEMA = {
    "type": "object",
    "required": ["summary"],
    "properties": {"summary": {"type": "string"}},
}
PROBABILITY = {
    "type": "object",
    "required": ["p_yes"],
    "properties": {"p_yes": {"type": "number", "minimum": 0, "maximum": 1}},
}


def _load_models(tmp_path, **models):
    path = tmp_path / "models.yaml"
    path.write_text(yaml.safe_dump({"models": models}), encoding="utf-8")
    return load_config(path, environ={})


def test_configured_summarize_writes_prompt_and_reads_output_file(tmp_path, offline_network):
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

    assert chat_role_json(config, "summarize", MESSAGES, SCHEMA) == {"summary": "Release approved."}
    prompt = capture.read_text(encoding="utf-8")
    assert 0 <= prompt.find(MESSAGES[0]["content"]) < prompt.find(MESSAGES[1]["content"])
    assert json.dumps(SCHEMA) not in prompt


@pytest.fixture
def recording_command(tmp_path, offline_network):
    log = tmp_path / "requests.jsonl"
    responses = tmp_path / "responses.json"
    script = tmp_path / "record.py"
    script.write_text(
        """
import json
import sys
from pathlib import Path

records, responses = map(Path, sys.argv[1:3])
argv = sys.argv[3:]
schema = Path(argv[0].removeprefix('schema=')) if argv else None
output = Path(argv[2].removeprefix('output=')) if argv else None
record = {'prompt': sys.stdin.buffer.read().decode('utf-8'), 'argv': argv}
if schema:
    record['schema'] = schema.read_text(encoding='utf-8')
previous = records.read_text(encoding='utf-8').splitlines() if records.exists() else []
with records.open('a', encoding='utf-8') as stream:
    print(json.dumps(record), file=stream)
reply = json.loads(responses.read_text(encoding='utf-8'))[len(previous)]
if output:
    output.write_text(reply, encoding='utf-8')
    print('unrelated output')
else:
    print(reply)
""",
        encoding="utf-8",
    )

    def configure(role, replies, *, argv=(), **options):
        responses.write_text(json.dumps(replies), encoding="utf-8")
        return _load_models(tmp_path, **{role: {
            "type": "command",
            "argv": [sys.executable, str(script), str(log), str(responses), *argv],
            **options,
        }})

    def records():
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

    return configure, records


def test_wrapped_reply_preserves_exact_numbers(recording_command):
    configure, records = recording_command
    config = configure(
        "classify", ['{"result": {"structured": {"p_yes": 0.4}}}'],
        output_field="result.structured",
    )
    assert chat_role_json(config, "classify", MESSAGES, PROBABILITY) == {"p_yes": Decimal("0.4")}
    assert len(records()) == 1


def _http_reply(content):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def _http_config(tmp_path, role, **options):
    return _load_models(tmp_path, **{role: {
        "type": "openai", "base_url": "http://model.example.test/v1", "model": "chat-model",
        **options,
    }})


@pytest.mark.parametrize("role", ["summarize", "answer", "classify", "judge"])
def test_each_chat_role_dispatches_to_both_adapters(
    role, tmp_path, recording_command, openai_transport,
):
    reply = '{"summary": "Ready"}'
    configure, records = recording_command
    config = configure(role, [reply])
    assert chat_role_json(config, role, MESSAGES, SCHEMA) == {"summary": "Ready"}
    record, = records()
    assert f"Reply with JSON matching this schema:\n{json.dumps(SCHEMA)}" in record["prompt"]

    fake = openai_transport(_http_reply(reply))
    http_config = _http_config(tmp_path, role)
    assert chat_role_json(http_config, role, MESSAGES, SCHEMA, transport=fake.transport) == {
        "summary": "Ready",
    }
    request, = fake.requests
    assert request["path"] == "/v1/chat/completions"
    assert request["body"]["messages"] == MESSAGES


def test_literal_tokens_and_fresh_files_during_correction(recording_command):
    configure, records = recording_command
    schema = {**SCHEMA, "description": "Реліз {out_file} {schema_file} {schema}"}
    config = configure(
        "answer", ["{}", '{"summary": "Ready"}'],
        argv=("schema={schema_file}", "prefix:{schema}", "output={out_file}", "", "{other}"),
    )

    assert chat_role_json(config, "answer", MESSAGES, schema) == {"summary": "Ready"}
    first, second = records()
    assert first["argv"][0] != second["argv"][0]
    assert first["argv"][2] != second["argv"][2]
    for record in (first, second):
        assert json.loads(record["schema"]) == schema
        assert record["argv"][1] == f"prefix:{record['schema']}"
        assert record["argv"][3:] == ["", "{other}"]
        assert "Reply with JSON matching this schema" not in record["prompt"]
    assert "constraint (required) failed" in second["prompt"]


@pytest.mark.parametrize("adapter", ["command", "openai"])
@pytest.mark.parametrize(("bad_reply", "detail"), [
    ("{bad", "invalid JSON"),
    ('{"p_yes": 1.0000000000000000000000001}', "JSON Schema constraint (maximum) failed"),
    ('{"p_yes": 0.1}', "role check failed"),
    ('{"p_yes": NaN}', "invalid JSON"),
])
def test_bounded_correction_and_next_item(
    adapter, bad_reply, detail, tmp_path, recording_command, openai_transport,
):
    configure, records = recording_command
    good = '{"p_yes": 0.4}'
    replies = [bad_reply, good, bad_reply, bad_reply, good]
    if adapter == "command":
        replies = ['{"nested": {"value": ' + reply + '}}' for reply in replies]
        config = configure("classify", replies, output_field="nested.value")
        transport = None
    else:
        config = _http_config(tmp_path, "classify", json_mode="prompt")
        fake = openai_transport(*map(_http_reply, replies))
        transport = fake.transport

    def call():
        return chat_role_json(
            config, "classify", MESSAGES, PROBABILITY,
            check=lambda result: result["p_yes"] >= Decimal("0.2"), transport=transport,
        )

    assert call() == {"p_yes": Decimal("0.4")}
    with pytest.raises(ProviderError, match="after one correction") as failure:
        call()
    assert detail in str(failure.value)
    assert call() == {"p_yes": Decimal("0.4")}

    if adapter == "command":
        prompts = [record["prompt"] for record in records()]
    else:
        prompts = [request["body"]["messages"][-1]["content"] for request in fake.requests]
    assert len(prompts) == 5
    assert prompts[0] == prompts[2] == prompts[4]
    assert prompts[1] == prompts[3]
    assert f"Correct the previous JSON reply ({detail})." in prompts[1]


@pytest.mark.parametrize("wrong_wrapper", ['{}', '{"nested": []}', '{"nested": {}}'])
def test_invalid_wrapper_gets_safe_correction(recording_command, wrong_wrapper):
    configure, records = recording_command
    config = configure(
        "classify", [wrong_wrapper, '{"nested": {"secret-field": {"p_yes": 0.4}}}'],
        output_field="nested.secret-field",
    )

    assert chat_role_json(config, "classify", MESSAGES, PROBABILITY) == {"p_yes": Decimal("0.4")}
    first, second = records()
    assert "Correct the previous JSON reply (missing or invalid output field)." in second["prompt"]
    assert "secret-field" not in first["prompt"] and "secret-field" not in second["prompt"]


@pytest.mark.parametrize("role", ["summarize", "answer", "classify", "judge", "embed"])
def test_unavailable_roles_do_not_open_providers(role, tmp_path, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("opened a provider for an unavailable chat role")

    monkeypatch.setattr("mnv.role_chat.CommandProvider", unexpected)
    monkeypatch.setattr("mnv.role_chat.OpenAIProvider", unexpected)
    config = _load_models(tmp_path)
    if role == "embed":
        config.models[role] = RoleConfig("command", {"argv": ["unused"]})
        with pytest.raises(ProviderError, match="embed.*cannot be used for chat"):
            chat_role_json(config, role, MESSAGES, SCHEMA)
    else:
        with pytest.raises(ProviderError, match=f"{role}.*off"):
            chat_role_json(config, role, MESSAGES, SCHEMA)
        del config.models[role]
        with pytest.raises(ProviderError, match=f"{role}.*off"):
            chat_role_json(config, role, MESSAGES, SCHEMA)


def test_command_launch_failure_bypasses_correction(tmp_path, monkeypatch):
    calls = []

    def fail(argv, **_kwargs):
        calls.append(argv)
        raise FileNotFoundError("private executable name")

    monkeypatch.setattr("mnv.command_provider.subprocess.Popen", fail)
    config = _load_models(tmp_path, answer={"type": "command", "argv": ["private executable name"]})
    with pytest.raises(ProviderError, match="answer command:") as failure:
        chat_role_json(config, "answer", MESSAGES, SCHEMA)
    assert "private executable name" not in str(failure.value)
    assert len(calls) == 1


@pytest.mark.parametrize("line_ending", ["\n", "\r\n"])
def test_command_failure_reports_safe_stderr_tail(
    tmp_path, monkeypatch, caplog, offline_network, line_ending,
):
    credential_parts = ("synthetic-key-head", "synthetic-key-tail")
    monkeypatch.setenv("TEST_ANSWER_KEY", "\n".join(credential_parts))
    monkeypatch.setenv("TEST_STDERR_LINE_ENDING", line_ending)
    script = tmp_path / "command.py"
    script.write_text(
        """
import os
import sys
from pathlib import Path

marker = Path(sys.argv[1])
if marker.exists():
    print('{"summary": "Recovered"}')
else:
    marker.touch()
    print('private stdout')
    print('old stderr', file=sys.stderr)
    print(os.environ['TEST_STDERR_LINE_ENDING'].join(os.environ['TEST_ANSWER_KEY'].splitlines()),
          file=sys.stderr)
    for i in range(18):
        print(f'diagnostic {i}', file=sys.stderr)
    print('boom', file=sys.stderr)
    sys.exit(3)
""",
        encoding="utf-8",
    )
    config = _load_models(
        tmp_path,
        summarize={"type": "command", "argv": [sys.executable, str(script), "first-attempt"]},
        answer={
            "type": "openai", "base_url": "http://model.example.test/v1", "model": "chat",
            "api_key_env": "TEST_ANSWER_KEY",
        },
    )
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ProviderError) as failure:
        chat_role_json(config, "summarize", MESSAGES, SCHEMA)

    header, *tail = str(failure.value).splitlines()
    assert "exited with code 3" in header
    assert tail[-19:] == [*(f"diagnostic {i}" for i in range(18)), "boom"]
    assert len(tail) <= 20
    for value in (*credential_parts, "private stdout", "old stderr", "first-attempt",
                  *(message["content"] for message in MESSAGES)):
        assert value not in str(failure.value)
        assert value not in caplog.text
    assert chat_role_json(config, "summarize", MESSAGES, SCHEMA) == {"summary": "Recovered"}


@pytest.mark.parametrize(("action", "diagnostic"), [
    ("timeout", "timed out"),
    ("absent", "could not execute command or read its output"),
    ("directory", "could not execute command or read its output"),
])
def test_command_output_failure_cleanup(tmp_path, offline_network, action, diagnostic):
    script = tmp_path / "command.py"
    attempts = tmp_path / "attempts.txt"
    pid_file = tmp_path / "pid.txt"
    script.write_text(
        """
import json
import os
import sys
import time
from pathlib import Path

action, attempts, pid_file, schema, output = sys.argv[1:]
attempts, schema, output = map(Path, (attempts, schema, output))
assert schema.is_file()
previous = attempts.exists()
with attempts.open('a', encoding='utf-8') as handle:
    print(output.parent, file=handle)
print('{"summary": "Wrong source"}')
if previous:
    output.write_text(json.dumps({'summary': 'Recovered'}), encoding='utf-8')
elif action == 'timeout':
    output.write_text('{}', encoding='utf-8')
    Path(pid_file).write_text(str(os.getpid()), encoding='utf-8')
    time.sleep(60)
elif action == 'directory':
    output.mkdir()
""",
        encoding="utf-8",
    )
    config = _load_models(tmp_path, answer={
        "type": "command", "timeout_s": 1,
        "argv": [sys.executable, str(script), action, str(attempts), str(pid_file),
                 "{schema_file}", "{out_file}"],
    })

    with pytest.raises(ProviderError, match=diagnostic):
        chat_role_json(config, "answer", MESSAGES, SCHEMA)
    first, = map(Path, attempts.read_text(encoding="utf-8").splitlines())
    assert not first.exists()
    if action == "timeout":
        with pytest.raises(ProcessLookupError):
            os.kill(int(pid_file.read_text(encoding="utf-8")), 0)

    assert chat_role_json(config, "answer", MESSAGES, SCHEMA) == {"summary": "Recovered"}
    first, second = map(Path, attempts.read_text(encoding="utf-8").splitlines())
    assert first != second
    assert not second.exists()


@pytest.mark.parametrize("source", ["stdout", "out_file"])
@pytest.mark.parametrize("invalid_attempts", [1, 2])
def test_command_corrects_invalid_utf8(tmp_path, offline_network, source, invalid_attempts):
    script = tmp_path / "command.py"
    log = tmp_path / "calls.jsonl"
    script.write_text(
        """
import json
import sys
from pathlib import Path

log = Path(sys.argv[1])
with log.open('a', encoding='utf-8') as calls:
    print(json.dumps([sys.stdin.read(), sys.argv[3]]), file=calls)
attempt = len(log.read_text(encoding='utf-8').splitlines())
reply = bytes([255]) if attempt <= int(sys.argv[2]) else b'{"summary":"Recovered"}'
if len(sys.argv) == 5:
    Path(sys.argv[4]).write_bytes(reply)
else:
    sys.stdout.buffer.write(reply)
""",
        encoding="utf-8",
    )
    argv = [sys.executable, str(script), str(log), str(invalid_attempts), "{schema_file}"]
    if source == "out_file":
        argv.append("{out_file}")
    config = _load_models(tmp_path, answer={"type": "command", "argv": argv})

    if invalid_attempts == 1:
        assert chat_role_json(config, "answer", MESSAGES, SCHEMA) == {"summary": "Recovered"}
    else:
        with pytest.raises(ProviderError, match="after one correction .*UTF-8"):
            chat_role_json(config, "answer", MESSAGES, SCHEMA)
        next_item = [{"role": "user", "content": "Next item"}]
        assert chat_role_json(config, "answer", next_item, SCHEMA) == {"summary": "Recovered"}

    calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert len(calls) == invalid_attempts + 1
    prompts = [prompt for prompt, _ in calls]
    assert MESSAGES[-1]["content"] in prompts[0]
    assert "Correct the previous JSON reply" not in prompts[0]
    assert prompts[1].startswith(prompts[0])
    assert "Correct the previous JSON reply" in prompts[1] and "UTF-8" in prompts[1]
    if invalid_attempts == 2:
        assert prompts[2] == "user:\nNext item"
    directories = [Path(path).parent for _, path in calls]
    assert len(set(directories)) == len(calls)
    assert all(not directory.exists() for directory in directories)


@pytest.fixture
def blocked_commands(tmp_path, offline_network):
    script = tmp_path / "block.py"
    script.write_text(
        """
import sys
import time
from pathlib import Path

directory = Path(sys.argv[1])
tag = sys.stdin.read().splitlines()[1]
(directory / f'{tag}.started').touch()
deadline = time.monotonic() + 10
while not (directory / 'release').exists():
    if time.monotonic() >= deadline:
        raise SystemExit('test did not release child')
    time.sleep(0.01)
print('{"summary": "Released"}')
""",
        encoding="utf-8",
    )

    def configure(**options):
        return _load_models(tmp_path, answer={
            "type": "command", "argv": [sys.executable, str(script), str(tmp_path)], **options,
        })

    def call(config, tag):
        return chat_role_json(config, "answer", [{"role": "user", "content": tag}], SCHEMA)

    return configure, call


def _await_started(directory, count, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if len(list(directory.glob("*.started"))) >= count:
            return True
        time.sleep(0.01)
    return False


@pytest.mark.parametrize(("options", "limit"), [({}, 1), ({"max_concurrency": 2}, 2)])
def test_command_concurrency_across_callers(tmp_path, monkeypatch, blocked_commands, options, limit):
    configure, call = blocked_commands
    callers = [configure(**options) for _ in range(limit + 1)]
    barrier = Barrier(len(callers) + 1, timeout=5)
    observed_timeouts = []
    communicate = subprocess.Popen.communicate

    def record_timeout(process, prompt, **kwargs):
        observed_timeouts.append(kwargs["timeout"])
        return communicate(process, prompt, **kwargs)

    def request(config, caller):
        barrier.wait()
        return call(config, f"caller-{caller}")

    monkeypatch.setattr(subprocess.Popen, "communicate", record_timeout)
    with ThreadPoolExecutor(max_workers=len(callers)) as executor:
        futures = [executor.submit(request, config, i) for i, config in enumerate(callers)]
        try:
            barrier.wait()
            assert _await_started(tmp_path, limit, timeout=5)
            assert not _await_started(tmp_path, limit + 1, timeout=0.3)
        finally:
            (tmp_path / "release").touch()
        assert [future.result(timeout=5) for future in futures] == [
            {"summary": "Released"},
        ] * len(callers)
    assert len(list(tmp_path.glob("*.started"))) == len(callers)
    assert observed_timeouts == [600] * len(callers)


def test_timed_out_invocation_preserves_other_active_slot(tmp_path, blocked_commands):
    configure, call = blocked_commands
    normal = configure(timeout_s=8, max_concurrency=2)
    short = configure(timeout_s=1, max_concurrency=2)
    with ThreadPoolExecutor(max_workers=2) as executor:
        survivor = executor.submit(call, normal, "survivor")
        try:
            assert _await_started(tmp_path, 1, timeout=5)
            with pytest.raises(ProviderError, match="^answer command: timed out$"):
                call(short, "holder")
            queued = executor.submit(call, normal, "next")
            assert _await_started(tmp_path, 3, timeout=3)
            assert not survivor.done()
        finally:
            (tmp_path / "release").touch()
        assert survivor.result(timeout=3) == queued.result(timeout=3) == {"summary": "Released"}


def test_command_slot_wait_is_bounded(tmp_path, blocked_commands):
    configure, call = blocked_commands
    holder = configure(timeout_s=8)
    waiter = configure(timeout_s=1)
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(call, holder, "holder")
        try:
            assert _await_started(tmp_path, 1, timeout=5)
            queued = executor.submit(call, waiter, "waiter")
            done, _ = wait([queued], timeout=3)
            assert queued in done, "a caller should time out while waiting for the command slot"
            with pytest.raises(ProviderError, match="timed out waiting for a command slot"):
                queued.result()
            assert not (tmp_path / "waiter.started").exists()
        finally:
            (tmp_path / "release").touch()
        assert first.result(timeout=5) == {"summary": "Released"}
    assert call(waiter, "next") == {"summary": "Released"}


@pytest.mark.parametrize("role", ["answer", "classify"])
def test_read_budget_bounds_slot_wait(role, blocked_commands):
    configure, _ = blocked_commands
    provider = CommandProvider(role, configure(timeout_s=5).models["answer"])
    assert provider._slots.acquire(blocking=False)
    try:
        with read_budget(0.1), pytest.raises(TimeoutError):
            provider.request(MESSAGES, SCHEMA)
    finally:
        provider._slots.release()


@pytest.mark.parametrize("cancel_during_attempt", [False, True])
def test_expired_command_never_launches(blocked_commands, monkeypatch, cancel_during_attempt):
    configure, _ = blocked_commands
    with read_budget(10) as budget:
        provider = CommandProvider(
            "answer", configure().models["answer"],
            before_attempt=lambda prompt: budget.cancelled.set(),
        )
        if not cancel_during_attempt:
            budget.deadline = time.monotonic()
        monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: pytest.fail("late launch"))
        with pytest.raises(TimeoutError):
            provider.request(MESSAGES, SCHEMA)
        assert provider._slots.acquire(blocking=False)
        provider._slots.release()


def test_command_budget_stops_running_child(tmp_path, blocked_commands, monkeypatch):
    configure, call = blocked_commands
    config = configure(timeout_s=5)
    communicate = subprocess.Popen.communicate
    children = []

    def record_child(process, *args, **kwargs):
        children.append(process)
        return communicate(process, *args, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "communicate", record_child)
    with read_budget(0.5), pytest.raises(TimeoutError):
        call(config, "running")
    assert (tmp_path / "running.started").exists()
    child, = children
    assert child.returncode is not None
    (tmp_path / "release").touch()
    with read_budget(1):
        assert call(config, "next") == {"summary": "Released"}


def test_shorter_command_timeout_stays_provider_error(blocked_commands):
    configure, call = blocked_commands
    with read_budget(5), pytest.raises(ProviderError, match="timed out"):
        call(configure(timeout_s=0.2), "running")


def test_command_argv_reaches_child_without_shell(tmp_path, monkeypatch, offline_network):
    monkeypatch.chdir(tmp_path)
    token = "$(touch mnv-shell-test)"
    config = _load_models(tmp_path, answer={
        "type": "command", "argv": [
            sys.executable, "-c", "import json, sys; print(json.dumps({'summary': sys.argv[1]}))",
            token,
        ],
    })

    assert chat_role_json(config, "answer", MESSAGES, SCHEMA) == {"summary": token}
    assert not (tmp_path / "mnv-shell-test").exists()


def test_http_transport_failure_bypasses_correction(tmp_path, openai_transport):
    fake = openai_transport(httpx.Response(401))
    config = _http_config(tmp_path, "answer")
    with pytest.raises(ProviderError, match="answer.*HTTP 401"):
        chat_role_json(config, "answer", MESSAGES, SCHEMA, transport=fake.transport)
    assert len(fake.requests) == 1


def test_matching_worker_with_unreadable_status_remains_tracked(monkeypatch):
    from unittest.mock import Mock

    from mnv import command_cleanup

    worker = Mock()
    worker.environ.return_value = {command_cleanup.INVOCATION_ENV: "current"}
    worker.status.side_effect = command_cleanup.psutil.AccessDenied(123)
    monkeypatch.setattr(command_cleanup.psutil, "pids", lambda: [123])
    monkeypatch.setattr(command_cleanup.psutil, "Process", lambda pid: worker)

    assert command_cleanup._invocation_workers("current", time.monotonic() + 2) == [worker]


def test_cleanup_follows_marked_successor_before_confirming_exit(monkeypatch):
    from unittest.mock import Mock

    from mnv import command_cleanup as cleanup

    launcher = Mock(pid=100)
    launcher.children.return_value = []
    successor = Mock(pid=202)
    successor.environ.return_value = {cleanup.INVOCATION_ENV: "current"}
    unrelated = Mock(pid=203)
    unrelated.environ.return_value = {cleanup.INVOCATION_ENV: "another"}
    live = {201}

    def inspect(pid):
        if pid == launcher.pid:
            return launcher
        if pid == 201:
            live.remove(201)
            live.update((202, 203))
            raise cleanup.psutil.NoSuchProcess(pid)
        return {202: successor, 203: unrelated}[pid]

    successor.kill.side_effect = lambda: live.remove(202)
    successor.is_running.side_effect = lambda: 202 in live
    monkeypatch.setattr(cleanup.psutil, "Process", inspect)
    monkeypatch.setattr(cleanup.psutil, "pids", lambda: sorted(live))
    monkeypatch.setattr(cleanup, "_windows_tree", Mock(return_value=True))
    monkeypatch.setattr(cleanup, "_kill_group", Mock())

    assert cleanup.stop_command(launcher, "current")
    assert live == {203}
    successor.kill.assert_called_once_with()
    unrelated.kill.assert_not_called()


@pytest.mark.parametrize("failure", ["marked", "unrelated", "persistent"])
def test_proc_environ_failure_during_cleanup(monkeypatch, failure):
    from itertools import chain, repeat
    from types import SimpleNamespace
    from unittest.mock import Mock

    from mnv import command_cleanup as cleanup

    launcher = Mock(pid=100)
    marked = Mock(pid=201)
    unrelated = Mock(pid=202)
    live = {marked.pid: marked, unrelated.pid: unrelated}
    launcher.children.return_value = []
    processes = {launcher.pid: launcher, **live}
    marked.is_running.side_effect = lambda: marked.pid in live
    marked.kill.side_effect = lambda: live.pop(marked.pid)
    marked.environ.return_value = {cleanup.INVOCATION_ENV: "current"}
    unrelated.environ.return_value = {cleanup.INVOCATION_ENV: "another"}
    error = SystemError("<built-in function proc_environ> returned a result with an exception set")
    if failure == "persistent":
        # A runaway retry exhausts the double even if the simulated clock stalls.
        unrelated.environ.side_effect = repeat(error, 1000)
    else:
        candidate = marked if failure == "marked" else unrelated
        candidate.environ.side_effect = chain([error], repeat(candidate.environ.return_value))

    now = 0.0

    def advance(seconds):
        nonlocal now
        now += seconds

    monkeypatch.setattr(cleanup, "time", SimpleNamespace(monotonic=lambda: now, sleep=advance))
    monkeypatch.setattr(cleanup.psutil, "Process", processes.__getitem__)
    monkeypatch.setattr(cleanup.psutil, "pids", lambda: list(live))
    monkeypatch.setattr(cleanup, "_kill_group", Mock())
    monkeypatch.setattr(cleanup, "_windows_tree", Mock(return_value=True))

    assert cleanup.stop_command(launcher, "current") is (failure != "persistent")
    assert now <= cleanup._CLEANUP_TIMEOUT_S
    if failure == "persistent":
        assert now == pytest.approx(cleanup._CLEANUP_TIMEOUT_S)
        assert unrelated.environ.call_count > 1
    marked.kill.assert_called_once_with()
    unrelated.kill.assert_not_called()


def test_cleanup_confirms_reaped_launcher_at_deadline(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import MagicMock, Mock

    from mnv import command_cleanup

    process = MagicMock(pid=123)
    root = MagicMock()
    root.children.return_value = []
    monkeypatch.setattr(command_cleanup.psutil, "Process", Mock(return_value=root))
    monkeypatch.setattr(command_cleanup, "_windows_tree", Mock(return_value=True))
    monkeypatch.setattr(command_cleanup, "_kill_group", Mock())
    monkeypatch.setattr(command_cleanup.psutil, "pids", Mock(return_value=[]))
    clock = Mock(side_effect=[0, 2, 2])
    monkeypatch.setattr(command_cleanup, "time", SimpleNamespace(monotonic=clock))

    assert command_cleanup.stop_command(process, "test-invocation")
    process.wait.assert_called_once_with(timeout=0)


def test_short_timeout_releases_slot_for_later_calls(tmp_path, offline_network):
    script = tmp_path / "no_children.py"
    script.write_text(
        """
import sys
import time

if 'slow request' in sys.stdin.read():
    time.sleep(2)
print('{"summary": "ready"}')
""",
        encoding="utf-8",
    )
    options = {"type": "command", "argv": [sys.executable, str(script)], "max_concurrency": 1}
    short = _load_models(tmp_path, answer={**options, "timeout_s": 0.001})
    normal = _load_models(tmp_path, answer={**options, "timeout_s": 1})
    with pytest.raises(ProviderError, match="^answer command: timed out$"):
        chat_role_json(short, "answer", [{"role": "user", "content": "slow request"}], SCHEMA)

    for _ in range(2):
        assert chat_role_json(normal, "answer", MESSAGES, SCHEMA) == {"summary": "ready"}


@pytest.fixture
def independent_worker(tmp_path, mode):
    if mode != "replaced_env":
        yield None
        return

    directory = tmp_path / "independent"
    directory.mkdir()
    invocation = uuid4().hex
    worker = subprocess.Popen([
        sys.executable, "-c",
        ("import sys, time; from pathlib import Path; "
         "Path(sys.argv[1]).touch(); time.sleep(30)"),
        str(directory / "worker.started"),
    ], env={**os.environ, "MNV_COMMAND_INVOCATION_ID": invocation},
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        assert _await_started(directory, 1, timeout=5)
        assert worker.poll() is None
        yield worker, invocation
    finally:
        if worker.poll() is None:
            worker.terminate()
        try:
            worker.wait(timeout=2)
        except subprocess.TimeoutExpired:
            worker.kill()
            worker.wait(timeout=2)


@pytest.mark.parametrize("mode", [
    "ordinary", "separate", "replaced_env",
    pytest.param("reparented-session", marks=pytest.mark.skipif(os.name != "posix",
                                                                reason="POSIX sessions")),
    pytest.param("reparented-group", marks=pytest.mark.skipif(os.name != "posix",
                                                              reason="POSIX process groups")),
])
def test_timeout_stops_launcher_work_before_queued_command(
    tmp_path, offline_network, mode, independent_worker,
):
    script = tmp_path / "launcher.py"
    script.write_text(
        """
import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

directory = Path(sys.argv[1])
if sys.argv[-1] == "child":
    if (directory / 'expected-invocation').exists():
        assert os.environ['MNV_COMMAND_INVOCATION_ID'] == (directory / 'expected-invocation').read_text()
        assert 'MNV_TEST_LAUNCHER_SENTINEL' not in os.environ
    # The lock is held for the child's lifetime and released by the OS on exit.
    db = sqlite3.connect(directory / 'work.db')
    db.execute('BEGIN EXCLUSIVE')
    (directory / 'child.started').touch()
    deadline = time.monotonic() + 10
    while not (directory / 'stop').exists() and time.monotonic() < deadline:
        time.sleep(0.01)
elif sys.argv[-1] == 'intermediate':
    subprocess.Popen([sys.executable, __file__, str(directory), 'child'],
                     start_new_session=sys.argv[2] == 'reparented-session')
elif 'first request' in sys.stdin.read():
    if sys.argv[2].startswith('reparented-'):
        subprocess.run([sys.executable, __file__, str(directory), sys.argv[2], 'intermediate'], check=True)
        # Signal that the launcher has reaped the intermediary.
        (directory / 'orphan.started').touch()
        time.sleep(10)
        sys.exit()
    separate = sys.argv[2] == 'separate'
    options = {'start_new_session': separate} if sys.platform != 'win32' else {
        'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP if separate else 0,
    }
    if sys.argv[2] == 'replaced_env':
        os.environ['MNV_TEST_LAUNCHER_SENTINEL'] = 'launcher only'
        invocation = os.environ['MNV_COMMAND_INVOCATION_ID']
        assert invocation
        (directory / 'expected-invocation').write_text(invocation)
        env = {'MNV_COMMAND_INVOCATION_ID': invocation}
        if sys.platform == 'win32':
            env['SystemRoot'] = os.environ['SystemRoot']
        options['env'] = env
    subprocess.run([sys.executable, __file__, str(directory), 'child'], check=True, **options)
else:
    db = sqlite3.connect(directory / 'work.db', timeout=0)
    try:
        db.execute('BEGIN EXCLUSIVE')
        summary = 'slot free'
    except sqlite3.OperationalError:
        summary = 'child still working'
    print(json.dumps({'summary': summary}))
""",
        encoding="utf-8",
    )
    options = {"type": "command", "argv": [sys.executable, str(script), str(tmp_path),
                                           mode],
               "max_concurrency": 1}
    holder = _load_models(tmp_path, answer={**options, "timeout_s": 2})
    waiter = _load_models(tmp_path, answer={**options, "timeout_s": 8})
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(chat_role_json, holder, "answer",
                                [{"role": "user", "content": "first request"}], SCHEMA)
        try:
            assert _await_started(tmp_path, 2 if mode.startswith("reparented-") else 1, timeout=5)
            queued = executor.submit(chat_role_json, waiter, "answer", MESSAGES, SCHEMA)
            assert not wait([queued], timeout=0.1).done
            with pytest.raises(ProviderError, match="^answer command: timed out$"):
                first.result(timeout=5)
            assert queued.result(timeout=5) == {"summary": "slot free"}
            if independent_worker is not None:
                worker, invocation = independent_worker
                assert invocation != (tmp_path / "expected-invocation").read_text()
                assert worker.poll() is None
        finally:
            (tmp_path / "stop").touch()


@pytest.mark.parametrize("failure", [
    "missing_root", "missing_tool", "tool_timeout", "nonzero", "unconfirmed", "live_child", "launcher_wait", "transient", "confirmed",
])
def test_windows_timeout_requires_confirmed_cleanup(tmp_path, monkeypatch, failure):
    from types import SimpleNamespace
    from unittest.mock import MagicMock, Mock

    from mnv import command_cleanup, command_provider

    role = RoleConfig("command", {"argv": [str(tmp_path / "launcher")], "timeout_s": 0.001})
    provider = command_provider.CommandProvider("answer", role)
    process = MagicMock(pid=123)
    timeout = subprocess.TimeoutExpired("launcher", 0.001)
    process.communicate.side_effect = timeout
    if failure == "launcher_wait":
        process.wait.side_effect = timeout
    run = Mock(return_value=subprocess.CompletedProcess([], 3 if failure == "nonzero" else 0))
    if failure == "missing_tool":
        run.side_effect = FileNotFoundError()
    if failure == "tool_timeout":
        run.side_effect = subprocess.TimeoutExpired("taskkill", 1)
    environ = {} if failure == "missing_root" else {"SystemRoot": "Windows"}
    monkeypatch.setattr(command_cleanup, "os", SimpleNamespace(name="nt", environ=environ))
    root = MagicMock()
    child = MagicMock()
    child.is_running.return_value = failure == "live_child"
    root.children.return_value = [child]
    monkeypatch.setattr(command_cleanup.psutil, "Process", Mock(return_value=root))
    if failure == "unconfirmed":
        child.is_running.side_effect = command_cleanup.psutil.AccessDenied(child.pid)
    if failure == "transient":
        child.is_running.side_effect = [command_cleanup.psutil.AccessDenied(child.pid), False]
    monkeypatch.setattr(command_cleanup.psutil, "pids", Mock(return_value=[]))
    launch = Mock(return_value=process)
    monkeypatch.setattr(subprocess, "Popen", launch)
    monkeypatch.setattr(subprocess, "run", run)

    with pytest.raises(ProviderError, match="^answer command: timed out$"):
        provider.request(MESSAGES, SCHEMA)
    child.kill.assert_called_once_with()
    process.kill.assert_called_once_with()
    process.wait.assert_called_once()
    assert role.options["timeout_s"] < process.wait.call_args.kwargs["timeout"] <= 2
    if failure == "missing_root":
        run.assert_not_called()
    else:
        run.assert_called_once()
        assert run.call_args.kwargs["timeout"] == 1

    if failure in {"confirmed", "transient"}:
        process.communicate.side_effect = None
        process.communicate.return_value = (b"done", b"")
        process.returncode = 0
        assert provider.request(MESSAGES, SCHEMA) == b"done"
    else:
        del provider
        start = time.monotonic()
        with pytest.raises(ProviderError, match="timed out waiting for a command slot"):
            command_provider.CommandProvider("answer", role).request(MESSAGES, SCHEMA)
        assert time.monotonic() - start < 3
        launch.assert_called_once()


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups")
def test_unrelated_orphan_session_does_not_consume_slot(tmp_path, offline_network):
    import psutil

    # Create the unrelated session *after* the command starts, then let its parent exit.
    unrelated = [
        sys.executable, "-c",
        ("import sys, time; from pathlib import Path; "
        "Path(sys.argv[1]).touch(); time.sleep(30)"), str(tmp_path / "unrelated.started"),
    ]
    command = """
import json, sys, time
from pathlib import Path
if 'holder' in sys.stdin.read():
    Path(sys.argv[1]).touch()
    time.sleep(30)
print(json.dumps({'summary': 'released'}))
"""
    options = {"type": "command", "argv": [
        sys.executable, "-c", command, str(tmp_path / "holder.started"),
    ]}
    holder = _load_models(tmp_path, answer={**options, "timeout_s": 2})
    waiter = _load_models(tmp_path, answer={**options, "timeout_s": 6})
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(chat_role_json, holder, "answer",
                                [{"role": "user", "content": "holder"}], SCHEMA)
        assert _await_started(tmp_path, 1, timeout=5)
        pid = subprocess.check_output([
            sys.executable, "-c",
            ("import subprocess, sys; print(subprocess.Popen(sys.argv[1:], "
            "start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid)"),
            *unrelated,
        ], timeout=3)
        worker = psutil.Process(int(pid))
        try:
            assert _await_started(tmp_path, 2, timeout=2)
            queued = executor.submit(chat_role_json, waiter, "answer", MESSAGES, SCHEMA)
            with pytest.raises(ProviderError, match="^answer command: timed out$"):
                first.result(timeout=5)
            assert queued.result(timeout=5) == {"summary": "released"}
            assert worker.is_running() and worker.status() != psutil.STATUS_ZOMBIE
        finally:
            worker.kill()
