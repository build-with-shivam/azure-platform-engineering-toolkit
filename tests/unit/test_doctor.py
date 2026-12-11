from typer.testing import CliRunner

from azeng.cli import app

runner = CliRunner()


def test_doctor_reports_required_and_optional_tools(monkeypatch):
    monkeypatch.setattr("azeng.commands.doctor.shutil.which", lambda name: None)

    result = runner.invoke(app, ["doctor"])

    assert "Python" in result.stdout
    assert "[WARN] Azure CLI" in result.stdout
    assert "[WARN] Terraform" in result.stdout
    assert "[WARN] Docker" in result.stdout
    assert "[WARN] Git" in result.stdout
