"""Application entry point and command registration."""

from __future__ import annotations

import typer

from azeng import __version__
from azeng.commands.config import config_app
from azeng.commands.doctor import doctor_command
from azeng.commands.golden_paths import golden_path_app
from azeng.commands.info import info_command
from azeng.commands.infrastructure import create_app, infrastructure_app
from azeng.commands.repositories import repo_app, rs_app
from azeng.core.exceptions import AzengError
from azeng.core.logging import configure_logging

app = typer.Typer(
    name="azeng",
    help="Azure Platform Engineering Toolkit",
    no_args_is_help=True,
)

app.add_typer(config_app, name="config")
app.add_typer(golden_path_app, name="golden-path")
app.add_typer(infrastructure_app, name="infra")
app.add_typer(create_app, name="create")
app.add_typer(repo_app, name="repo")
app.add_typer(rs_app, name="rs")


@app.command("version")
def version_command() -> None:
    """Display the toolkit version."""
    typer.echo(__version__)


app.command("info")(info_command)
app.command("doctor")(doctor_command)


@app.callback()
def main_callback() -> None:
    """Configure cross-cutting concerns for CLI invocations."""
    configure_logging()


def main() -> int:
    """Run the CLI with consistent application error handling."""
    try:
        app()
    except AzengError as exc:
        typer.echo(f"Error: {exc}", err=True)
        return 1
    return 0
