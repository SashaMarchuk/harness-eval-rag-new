"""Tests for mnv serve (ticket 29): the command runs the existing web app with uvicorn.

The pages and API it serves are specified in openspec/specs/.
"""

import socket
import subprocess
import sys
from pathlib import Path

import pytest
import uvicorn
from fastapi import FastAPI

from mnv import cli
from mnv.cli import main


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["serve"], ("127.0.0.1", 8000)),
        (["serve", "--host", "0.0.0.0", "--port", "9001"], ("0.0.0.0", 9001)),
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

    def recording_create_app(index_dir):
        app = real_create_app(index_dir)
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

    assert main(argv) == 0

    assert len(built) == 1
    index_dir, built_app = built[0]
    assert index_dir == Path("index")
    assert len(runs) == 1
    app, kwargs = runs[0]
    assert isinstance(app, FastAPI)
    assert app is built_app
    host, port = expected
    assert kwargs == {"host": host, "port": port, "workers": 1}



@pytest.mark.parametrize("configured", [False, True])
def test_serve_redacts_credential_in_uvicorn_bind_error(tmp_path, configured):
    (tmp_path / "mnv.yaml").write_text(
        "models: {answer: {api_key_env: TEST_KEY}}", encoding="utf-8"
    )
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = str(listener.getsockname()[1])
        result = subprocess.run(
            [str(Path(sys.executable).with_name("mnv")), "serve", "--port", port],
            cwd=tmp_path, env={"TEST_KEY": port} if configured else {}, capture_output=True, text=True,
            check=False, timeout=10,
        )

    assert result.returncode == 3
    assert result.stdout == ""
    errors = [line for line in result.stderr.splitlines() if line.startswith("ERROR:")]
    assert len(errors) == 1
    if configured:
        assert errors[0].endswith("<redacted>")
        assert port not in result.stderr
    else:
        assert port in errors[0]
        assert "address already in use" in errors[0].lower()
