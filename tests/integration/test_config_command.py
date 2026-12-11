from pathlib import Path

from typer.testing import CliRunner

from azeng.cli import app

runner = CliRunner()


def test_config_show_uses_explicit_file_and_redacts(tmp_path: Path):
    config_file = tmp_path / "config.toml"
    config_file.write_text(
        '[custom]\ntoken = "do-not-display"\n',
        encoding="utf-8",
    )

    result = runner.invoke(app, ["config", "show", "--config", str(config_file)])

    assert result.exit_code == 0
    assert "<redacted>" in result.stdout
    assert "do-not-display" not in result.stdout
