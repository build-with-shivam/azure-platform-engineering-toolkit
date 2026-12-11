"""Toolkit information command."""

import typer

from azeng import __version__


def info_command() -> None:
    """Display project status and supported module areas."""
    typer.echo("Azure Platform Engineering Toolkit")
    typer.echo(f"Version: {__version__}")
    typer.echo("Development phase: 1 - Foundation and CLI Framework")
    typer.echo("Supported modules:")
    for module in (
        "golden_paths",
        "azure_devops",
        "infrastructure",
        "governance",
        "cloudops",
        "ai",
    ):
        typer.echo(f"  - {module}")
