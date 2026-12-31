import os
from pathlib import Path

import pytest

from azeng.core.config import load_config, redact_secrets
from azeng.core.exceptions import ConfigurationError


def test_loads_defaults(tmp_path: Path):
    config, source = load_config(tmp_path / "missing.toml")

    assert source.exists is False
    assert config["logging"]["level"] == "INFO"
    assert config["doctor"]["required_python"] == "3.11"
    assert config["golden_paths"]["template_dirs"] == []


def test_loads_toml_and_environment_override(tmp_path: Path, monkeypatch):
    config_file = tmp_path / "config.toml"
    config_file.write_text(
        '[logging]\nlevel = "WARNING"\n\n[custom]\ntoken = "secret-value"\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("AZENG_LOG_LEVEL", "DEBUG")

    config, source = load_config(config_file)

    assert source.exists is True
    assert config["logging"]["level"] == "DEBUG"
    assert config["custom"]["token"] == "secret-value"


def test_template_directories_can_be_set_with_environment_variable(
    tmp_path: Path,
    monkeypatch,
):
    monkeypatch.setenv(
        "AZENG_GOLDEN_PATHS_TEMPLATE_DIRS",
        f"{tmp_path / 'first'}{os.pathsep}{tmp_path / 'second'}",
    )

    config, _ = load_config(tmp_path / "missing.toml")

    assert config["golden_paths"]["template_dirs"] == [
        str(tmp_path / "first"),
        str(tmp_path / "second"),
    ]


def test_invalid_toml_raises_configuration_error(tmp_path: Path):
    config_file = tmp_path / "config.toml"
    config_file.write_text("[broken\n", encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_config(config_file)


def test_redacts_secret_like_keys():
    result = redact_secrets(
        {"password": "top-secret", "host": "example.internal", "nested": {"api_key": "123"}}
    )

    assert result["password"] == "<redacted>"
    assert result["host"] == "example.internal"
    assert result["nested"]["api_key"] == "<redacted>"
