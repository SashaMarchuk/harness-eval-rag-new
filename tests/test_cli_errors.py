import pytest

from mnv import cli


@pytest.mark.parametrize("arguments", [
    ["demo", "--unknown"],
    ["demo", "extra"],
])
def test_demo_usage_error(arguments, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda _: pytest.fail("unexpected config read"))
    assert cli.main(arguments) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "mnv: error: invalid demo arguments. Use mnv demo [--download].\n"
