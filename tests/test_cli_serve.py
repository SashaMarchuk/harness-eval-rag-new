"""Tests for mnv serve (ticket 29): the command runs the existing web app with uvicorn.

The pages and API it serves are specified in openspec/specs/.
"""

import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

import pytest
import uvicorn
from fastapi import FastAPI

from mnv import cli
from mnv.cli import main


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["serve"], ("127.0.0.1", 8000)),
        (["serve", "--host", "localhost", "--port", "9001"], ("localhost", 9001)),
        (["serve", "--host", "127.0.0.2"], ("127.0.0.2", 8000)),
        (["serve", "--host", "::1"], ("::1", 8000)),
        (["serve", "--host", "0.0.0.0"], None),
        (["serve", "--host", "::"], None),
        (["serve", "--host", "192.0.2.1"], None),
        (["serve", "--host", "example.org"], None),
        (["serve", "--port", "0"], ("127.0.0.1", 0)),
        (["serve", "--host", ""], "--host must not be empty"),
        (["serve", "--port", "-1"], "--port must be between 0 and 65535"),
        (["serve", "--port", "65536"], "--port must be between 0 and 65535"),
    ],
)
def test_serve_validates_options_and_runs_uvicorn(monkeypatch, capsys, argv, expected):
    runs = []

    def fake_run(app, **kwargs):
        runs.append((app, kwargs))

    monkeypatch.setattr(uvicorn, "run", fake_run)

    built = []
    real_create_app = cli.create_app

    def recording_create_app(index_dir, *, config):
        app = real_create_app(index_dir, config=config)
        built.append((index_dir, app))
        return app

    monkeypatch.setattr(cli, "create_app", recording_create_app)

    if isinstance(expected, str):
        with pytest.raises(SystemExit) as exc:
            main(argv)
        assert exc.value.code == 2
        assert expected in capsys.readouterr().err
        assert built == runs == []
        return

    if expected is None:
        assert main(argv) == 1
        output = capsys.readouterr()
        assert output.out == ""
        line, = output.err.splitlines()
        assert "mnv serve" in line and "local only" in line and "mnv server" in line
        assert built == runs == []
        return

    assert main(argv) == 0

    assert len(built) == 1
    index_dir, built_app = built[0]
    assert index_dir == Path(os.environ["MNV_HOME"])
    assert len(runs) == 1
    app, kwargs = runs[0]
    assert isinstance(app, FastAPI)
    assert app is built_app
    host, port = expected
    assert kwargs.pop("log_config")["handlers"]["default"]["filters"] == ["bind"]
    assert kwargs == {"host": host, "port": port, "workers": 1}



def test_serve_keeps_configured_directory_before_store_exists(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("index_dir: notes\nmodels: {embed: {type: hash}}\n")
    apps = []
    monkeypatch.setattr(cli, "_run_listener", lambda args, app, secrets: apps.append(app) or 0)
    assert main(["serve"]) == 0
    from fastapi.testclient import TestClient

    client = TestClient(apps[0])
    assert client.get("/api/search", params={"q": "budget"}).status_code == 503
    Path("weekly.txt").write_text("Ann: Review the budget")
    assert main(["ingest", "weekly.txt", "--store", "notes"]) == 0
    assert client.get("/api/search", params={"q": "budget"}).json()[0]["meeting_id"] == "weekly"
    assert not Path("index").exists()


@pytest.mark.parametrize("configured", [False, True])
@pytest.mark.parametrize("debug", [False, True])
def test_serve_redacts_credential_in_uvicorn_bind_error(tmp_path, configured, debug):
    (tmp_path / "mnv.yaml").write_text(
        "models: {answer: {api_key_env: TEST_KEY}}", encoding="utf-8"
    )
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = str(listener.getsockname()[1])
        result = subprocess.run(
            [str(Path(sys.executable).with_name("mnv")), *(["--debug"] if debug else []), "serve", "--port", port],
            cwd=tmp_path, env={"MNV_HOME": os.environ["MNV_HOME"], "TEST_KEY": port} if configured else {"MNV_HOME": os.environ["MNV_HOME"]}, capture_output=True, text=True,
            check=False, timeout=10,
        )

    assert result.returncode == 3
    assert result.stdout == ""
    lines = result.stderr.splitlines()
    errors = [line for line in lines if line.startswith("mnv: error: ")]
    assert len(errors) == 1
    if debug:
        assert "Traceback (most recent call last):" in lines
        assert "in startup" in result.stderr
        assert "handling point" not in result.stderr
    else:
        assert lines == errors
    assert errors[0].startswith("mnv: error: ")
    assert errors[0].endswith(". Check the host and port.")
    if configured:
        assert errors[0].endswith("<redacted>. Check the host and port.")
        assert port not in result.stderr
    else:
        assert port in errors[0]
        assert "address already in use" in errors[0].lower()


def test_serve_redacts_configured_value_in_access_output(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        "models: {answer: {api_key_env: TEST_KEY}}", encoding="utf-8"
    )
    synthetic_value = "openapi.json"
    stdout_path = tmp_path / "stdout.log"
    stderr_path = tmp_path / "stderr.log"
    with stdout_path.open("wb") as stdout, stderr_path.open("wb") as stderr:
        process = subprocess.Popen(
            [str(Path(sys.executable).with_name("mnv")), "serve", "--port", "0"],
            cwd=tmp_path, env={"MNV_HOME": os.environ["MNV_HOME"], "TEST_KEY": synthetic_value}, stdout=stdout, stderr=stderr,
        )
        try:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                assert process.poll() is None, "mnv serve exited before startup"
                startup = re.search(
                    r"Uvicorn running on http://127\.0\.0\.1:(\d+)",
                    stderr_path.read_text(encoding="utf-8"),
                )
                if startup is not None:
                    port = int(startup.group(1))
                    break
                time.sleep(0.05)
            else:
                pytest.fail("mnv serve did not start before the deadline")

            opener = build_opener(ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{port}/openapi.json", timeout=5) as response:
                assert response.status == 200
                assert json.load(response)["info"]["title"] == "mnv API"
            with opener.open(f"http://127.0.0.1:{port}/", timeout=5) as response:
                assert response.status == 200
                assert response.headers.get_content_type() == "text/html"
                assert response.read()
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    access_output = stdout_path.read_text(encoding="utf-8")
    diagnostic_output = stderr_path.read_text(encoding="utf-8")
    assert "<redacted>" in access_output.splitlines()
    assert synthetic_value not in access_output
    assert synthetic_value not in diagnostic_output
    assert any(
        re.search(r'127\.0\.0\.1:\d+\s+-\s+"GET / HTTP/\d+\.\d+"\s+200\b', line)
        for line in access_output.splitlines()
    )
