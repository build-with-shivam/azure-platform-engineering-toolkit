"""Local environment prerequisite checks."""

from __future__ import annotations

import shutil
import sys

import typer


def doctor_command() -> None:
    """Check required and optional local tooling."""
    exit_code = 0
    python_ok = sys.version_info >= (3, 11)
    status = "OK" if python_ok else "FAIL"
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    typer.echo(f"[{status}] Python {python_version} (>= 3.11 required)")
    if not python_ok:
        exit_code = 1

    checks = (
        ("Azure CLI", "az"),
        ("Terraform", "terraform"),
        ("Docker", "docker"),
        ("Git", "git"),
    )
    for label, executable in checks:
        location = shutil.which(executable)
        if location:
            typer.echo(f"[OK] {label}: found at {location}")
        else:
            typer.echo(f"[WARN] {label}: not found in PATH")

    raise typer.Exit(code=exit_code)
