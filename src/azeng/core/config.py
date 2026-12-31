"""Configuration loading and safe effective-config rendering."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from azeng.core.exceptions import ConfigurationError

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "azeng" / "config.toml"
SECRET_MARKERS = ("secret", "token", "password", "credential", "key")


@dataclass(frozen=True)
class ConfigSource:
    """Metadata about a loaded configuration source."""

    path: Path | None
    exists: bool


def default_config() -> dict[str, Any]:
    return {
        "logging": {"level": "INFO"},
        "doctor": {"required_python": "3.11"},
        "golden_paths": {"template_dirs": []},
    }


def load_config(path: Path | None = None) -> tuple[dict[str, Any], ConfigSource]:
    """Load defaults, an optional TOML file, and AZENG_* overrides."""
    config = default_config()
    source_path = path or DEFAULT_CONFIG_PATH

    if source_path.exists():
        try:
            with source_path.open("rb") as file:
                file_config = tomllib.load(file)
        except (tomllib.TOMLDecodeError, OSError) as exc:
            raise ConfigurationError(
                f"Could not load configuration from {source_path}: {exc}"
            ) from exc
        merge_dict(config, file_config)

    for name, value in os.environ.items():
        if not name.startswith("AZENG_"):
            continue
        key = name.removeprefix("AZENG_").lower()
        if key in {"log_level"}:
            config.setdefault("logging", {})["level"] = value
        elif name == "AZENG_GOLDEN_PATHS_TEMPLATE_DIRS":
            config.setdefault("golden_paths", {})["template_dirs"] = [
                item for item in value.split(os.pathsep) if item
            ]
        elif "." in key:
            set_nested(config, key, value)

    return config, ConfigSource(path=source_path, exists=source_path.exists())


def merge_dict(base: dict[str, Any], override: dict[str, Any]) -> None:
    """Recursively merge configuration mappings."""
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge_dict(base[key], value)
        else:
            base[key] = value


def set_nested(config: dict[str, Any], dotted_key: str, value: str) -> None:
    keys = dotted_key.split(".")
    target = config
    for key in keys[:-1]:
        target = target.setdefault(key, {})
        if not isinstance(target, dict):
            raise ConfigurationError(f"Invalid configuration override: {dotted_key}")
    target[keys[-1]] = value


def redact_secrets(value: Any, key: str = "") -> Any:
    """Redact likely secret values recursively for safe display."""
    if isinstance(value, dict):
        return {
            child_key: redact_secrets(child_value, child_key)
            for child_key, child_value in value.items()
        }
    if any(marker in key.lower() for marker in SECRET_MARKERS):
        return "<redacted>" if value not in (None, "") else value
    return value
