from typer.testing import CliRunner

from azeng import __version__
from azeng.cli import app, main
from azeng.core.exceptions import AzengError

runner = CliRunner()


def test_help_lists_phase_one_commands():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "version" in result.stdout
    assert "info" in result.stdout
    assert "config" in result.stdout
    assert "doctor" in result.stdout
    assert "infra" in result.stdout
    assert "create" in result.stdout


def test_version_command():
    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0
    assert result.stdout.strip() == __version__


def test_info_command():
    result = runner.invoke(app, ["info"])

    assert result.exit_code == 0
    assert "Azure Platform Engineering Toolkit" in result.stdout
    assert "golden_paths" in result.stdout
    assert "ai" in result.stdout


def test_main_reports_domain_errors_without_traceback(monkeypatch, capsys):
    def fail():
        raise AzengError("expected failure")

    monkeypatch.setattr("azeng.cli.app", fail)

    assert main() == 1
    captured = capsys.readouterr()
    assert captured.err.strip() == "Error: expected failure"
