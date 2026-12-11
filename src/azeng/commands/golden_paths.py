"""Golden Path CLI commands."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from azeng.modules.golden_paths.generator import (
    BUILTIN_TEMPLATES,
    generate_project,
)

golden_path_app = typer.Typer(help="Generate standardized project starters.")


@golden_path_app.command("list")
def list_templates() -> None:
    """List available built-in project templates."""
    typer.echo("Available Golden Path templates:")
    for template in BUILTIN_TEMPLATES:
        typer.echo(f"  {template.name:12} {template.description}")


@golden_path_app.command("generate")
def generate(
    template: Annotated[str, typer.Argument(help="Template name, e.g. python-api.")],
    name: Annotated[str, typer.Option("--name", "-n", help="Name for the new project.")],
    output: Annotated[
        Path,
        typer.Option(
            "--output",
            "-o",
            help="Parent directory where the new project directory will be created.",
        ),
    ] = Path("."),
) -> None:
    """Generate a project from a built-in template without overwriting files."""
    destination = generate_project(template, name, output)
    typer.echo(f"Created {template} project at {destination}")
    typer.echo(f"Next: cd {destination} && python -m pip install -e '.[dev]'")
