"""Built-in Golden Path template discovery and project generation."""

from __future__ import annotations

import re
from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path

from azeng.core.exceptions import AzengError

PROJECT_NAME_PATTERN = re.compile(r"^[A-Za-z](?:[A-Za-z0-9_-]{0,61}[A-Za-z0-9])?$")


@dataclass(frozen=True)
class Template:
    """Description of a built-in project template."""

    name: str
    description: str


BUILTIN_TEMPLATES = (
    Template(
        name="python-api",
        description="FastAPI service with tests, Dockerfile, and local development docs.",
    ),
)


def generate_project(template_name: str, project_name: str, output: Path) -> Path:
    """Render a built-in template into a new, non-existing project directory."""
    if template_name not in {template.name for template in BUILTIN_TEMPLATES}:
        available = ", ".join(template.name for template in BUILTIN_TEMPLATES)
        raise AzengError(f"Unknown template '{template_name}'. Available templates: {available}")

    if not PROJECT_NAME_PATTERN.fullmatch(project_name):
        raise AzengError(
            "Project name must start with a letter and contain only letters, "
            "numbers, hyphens, or underscores (up to 63 characters)."
        )

    normalized_name = project_name.lower().replace("_", "-")
    package_name = normalized_name.replace("-", "_")
    output_root = output.expanduser()
    try:
        output_root.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise AzengError(f"Could not create output directory {output_root}: {exc}") from exc
    destination = output_root / normalized_name

    if destination.exists() or destination.is_symlink():
        raise AzengError(f"Destination already exists: {destination}")

    template_root = resources.files("azeng.modules.golden_paths.templates")
    rendered_files = _render_files(
        template_root,
        template_name,
        normalized_name,
        package_name,
    )

    try:
        destination.mkdir()
    except FileExistsError as exc:
        raise AzengError(f"Destination already exists: {destination}") from exc
    except OSError as exc:
        raise AzengError(f"Could not create project directory {destination}: {exc}") from exc

    try:
        for relative_path, content in rendered_files:
            target = destination / relative_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise AzengError(
            f"Could not finish generating project at {destination}; "
            f"the destination may be incomplete: {exc}"
        ) from exc

    return destination


def _render_files(
    root: Traversable,
    template_name: str,
    project_name: str,
    package_name: str,
) -> list[tuple[Path, str]]:
    replacements = {
        "__PROJECT_NAME__": project_name,
        "__PACKAGE_NAME__": package_name,
    }
    rendered: list[tuple[Path, str]] = []

    prefix = f"{template_name}--"
    for item in sorted(root.iterdir(), key=lambda entry: entry.name):
        if (
            not item.is_file()
            or not item.name.startswith(prefix)
            or not item.name.endswith(".tmpl")
        ):
            continue
        relative_name = item.name.removesuffix(".tmpl").removeprefix(prefix)
        output_path = Path(
            *(_replace_placeholders(part, replacements) for part in relative_name.split("--"))
        )
        content = _replace_placeholders(item.read_text(encoding="utf-8"), replacements)
        rendered.append((output_path, content))

    return rendered


def _replace_placeholders(value: str, replacements: dict[str, str]) -> str:
    for placeholder, replacement in replacements.items():
        value = value.replace(placeholder, replacement)
    return value
