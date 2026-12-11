"""Configuration command group."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from azeng.core.config import load_config, redact_secrets

config_app = typer.Typer(help="View toolkit configuration.")


@config_app.command("show")
def show_config(
    path: Annotated[
        Path | None,
        typer.Option(
            "--config",
            "-c",
            help="Load configuration from a specific TOML file.",
        ),
    ] = None,
) -> None:
    """Display effective configuration with secret-like values redacted."""
    config, source = load_config(path)
    typer.echo(f"Config file: {source.path} ({'loaded' if source.exists else 'not found'})")
    typer.echo(json.dumps(redact_secrets(config), indent=2, sort_keys=True))
