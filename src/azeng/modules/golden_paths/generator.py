"""Manifest-driven Golden Path template discovery and project generation."""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from itertools import product
from pathlib import Path

from azeng.core.exceptions import AzengError

MANIFEST_SUFFIX = "--manifest.toml"
MANIFEST_SCHEMA_VERSION = 1
PROJECT_NAME_PATTERN = re.compile(r"^[A-Za-z](?:[A-Za-z0-9_-]{0,61}[A-Za-z0-9])?$")
TEMPLATE_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
VARIABLE_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
PLACEHOLDER_PATTERN = re.compile(r"^__[A-Z][A-Z0-9_]*__$")
UNRESOLVED_PLACEHOLDER_PATTERN = re.compile(r"__[A-Z][A-Z0-9_]*__")
TEMPLATE_VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")
VALUE_SOURCES = {"project_name", "package_name"}


@dataclass(frozen=True)
class TemplateVariable:
    """A declared value that can be rendered into a template."""

    name: str
    placeholder: str
    description: str
    default: str | None = None
    pattern: str | None = None
    item_pattern: str | None = None
    source: str | None = None


@dataclass(frozen=True)
class TemplateExpansion:
    """A repeated file-rendering value sourced from a list variable."""

    placeholder: str
    variable: str


@dataclass(frozen=True)
class TemplateFileCondition:
    """A manifest condition that controls whether a template file is rendered."""

    filename: str
    variable: str
    value: str


@dataclass(frozen=True)
class Template:
    """Versioned metadata and source location for a Golden Path template."""

    name: str
    version: str
    description: str
    variables: tuple[TemplateVariable, ...]
    expansions: tuple[TemplateExpansion, ...]
    conditional_files: tuple[TemplateFileCondition, ...]
    source: Traversable


def discover_templates(
    root: Traversable | None = None,
    *,
    additional_roots: Iterable[Traversable] = (),
) -> tuple[Template, ...]:
    """Discover and validate packaged and explicitly supplied templates."""
    template_roots = (
        root or resources.files("azeng.modules.golden_paths.templates"),
        *additional_roots,
    )
    templates = tuple(
        _read_manifest(manifest, template_root)
        for template_root in template_roots
        for manifest in sorted(
            (
                item
                for item in template_root.iterdir()
                if item.is_file() and item.name.endswith(MANIFEST_SUFFIX)
            ),
            key=lambda item: item.name,
        )
    )
    names = [template.name for template in templates]
    if len(names) != len(set(names)):
        raise AzengError("Template manifests must have unique template names.")
    return tuple(sorted(templates, key=lambda template: template.name))


def validate_template(
    template_name: str,
    project_name: str,
    variables: Mapping[str, str] | None = None,
    *,
    template_dirs: Iterable[Traversable] = (),
) -> Template:
    """Validate a template and its rendered files without writing a project."""
    template, _, _ = _prepare_project(template_name, project_name, variables, template_dirs)
    return template


def generate_project(
    template_name: str,
    project_name: str,
    output: Path,
    variables: Mapping[str, str] | None = None,
    *,
    template_dirs: Iterable[Traversable] = (),
) -> Path:
    """Render a declared template into a new, non-existing project directory."""
    _, normalized_name, rendered_files = _prepare_project(
        template_name,
        project_name,
        variables,
        template_dirs,
    )

    output_root = output.expanduser()
    try:
        output_root.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise AzengError(f"Could not create output directory {output_root}: {exc}") from exc
    destination = output_root / normalized_name

    if destination.exists() or destination.is_symlink():
        raise AzengError(f"Destination already exists: {destination}")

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


def _prepare_project(
    template_name: str,
    project_name: str,
    variables: Mapping[str, str] | None,
    template_dirs: Iterable[Traversable],
) -> tuple[Template, str, list[tuple[Path, str]]]:
    """Resolve and render a project in memory for validation or generation."""
    templates = discover_templates(additional_roots=template_dirs)
    template = next((item for item in templates if item.name == template_name), None)
    if template is None:
        available = ", ".join(item.name for item in templates) or "none"
        raise AzengError(f"Unknown template '{template_name}'. Available templates: {available}")

    if not PROJECT_NAME_PATTERN.fullmatch(project_name):
        raise AzengError(
            "Project name must start with a letter and contain only letters, "
            "numbers, hyphens, or underscores (up to 63 characters)."
        )

    normalized_name = project_name.lower().replace("_", "-")
    package_name = normalized_name.replace("-", "_")
    replacements = _resolve_variables(template, normalized_name, package_name, variables or {})
    rendered_files = _render_files(template.source, template, replacements)

    return template, normalized_name, rendered_files


def _read_manifest(manifest: Traversable, template_root: Traversable) -> Template:
    try:
        document = tomllib.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise AzengError(f"Could not read template manifest {manifest.name}: {exc}") from exc

    if (
        type(document.get("schema_version")) is not int
        or document["schema_version"] != MANIFEST_SCHEMA_VERSION
    ):
        raise AzengError(
            f"Unsupported schema_version in {manifest.name}; expected {MANIFEST_SCHEMA_VERSION}."
        )

    name = _required_string(document, "name", manifest.name)
    if not TEMPLATE_NAME_PATTERN.fullmatch(name):
        raise AzengError(f"Invalid template name '{name}' in {manifest.name}.")
    if manifest.name != f"{name}{MANIFEST_SUFFIX}":
        raise AzengError(f"Manifest filename does not match template name '{name}'.")

    version = _required_string(document, "version", manifest.name)
    if not TEMPLATE_VERSION_PATTERN.fullmatch(version):
        raise AzengError(f"Invalid template version '{version}' in {manifest.name}.")

    description = _required_string(document, "description", manifest.name)
    raw_variables = document.get("variables", {})
    if not isinstance(raw_variables, dict):
        raise AzengError(f"Variables in {manifest.name} must be a TOML table.")

    variables = tuple(
        _read_variable(name, definition, manifest.name)
        for name, definition in sorted(raw_variables.items())
    )
    variables_by_name = {variable.name: variable for variable in variables}
    raw_expansions = document.get("expansions", {})
    if not isinstance(raw_expansions, dict):
        raise AzengError(f"Expansions in {manifest.name} must be a TOML table.")
    expansions = tuple(
        _read_expansion(name, definition, manifest.name, variables_by_name)
        for name, definition in sorted(raw_expansions.items())
    )
    conditional_files = _read_conditional_files(
        document.get("conditional_files", {}),
        manifest.name,
        name,
        variables_by_name,
    )
    placeholders = [variable.placeholder for variable in variables]
    placeholders.extend(expansion.placeholder for expansion in expansions)
    if len(placeholders) != len(set(placeholders)):
        raise AzengError(f"Template placeholders must be unique in {manifest.name}.")

    return Template(
        name=name,
        version=version,
        description=description,
        variables=variables,
        expansions=expansions,
        conditional_files=conditional_files,
        source=template_root,
    )


def _read_variable(name: str, definition: object, manifest_name: str) -> TemplateVariable:
    if not VARIABLE_NAME_PATTERN.fullmatch(name):
        raise AzengError(f"Invalid variable name '{name}' in {manifest_name}.")
    if not isinstance(definition, dict):
        raise AzengError(f"Variable '{name}' in {manifest_name} must be a TOML table.")

    placeholder = _required_string(definition, "placeholder", manifest_name)
    if not PLACEHOLDER_PATTERN.fullmatch(placeholder):
        raise AzengError(f"Invalid placeholder for variable '{name}' in {manifest_name}.")
    description = _required_string(definition, "description", manifest_name)

    default = definition.get("default")
    if default is not None and not isinstance(default, str):
        raise AzengError(f"Default for variable '{name}' in {manifest_name} must be a string.")

    pattern = definition.get("pattern")
    if pattern is not None:
        if not isinstance(pattern, str):
            raise AzengError(f"Pattern for variable '{name}' in {manifest_name} must be a string.")
        try:
            re.compile(pattern)
        except re.error as exc:
            raise AzengError(
                f"Invalid pattern for variable '{name}' in {manifest_name}: {exc}"
            ) from exc

    item_pattern = definition.get("item_pattern")
    if item_pattern is not None:
        if not isinstance(item_pattern, str):
            raise AzengError(
                f"Item pattern for variable '{name}' in {manifest_name} must be a string."
            )
        try:
            re.compile(item_pattern)
        except re.error as exc:
            raise AzengError(
                f"Invalid item pattern for variable '{name}' in {manifest_name}: {exc}"
            ) from exc
        if pattern is not None:
            raise AzengError(
                f"Variable '{name}' in {manifest_name} cannot declare both pattern "
                "and item_pattern."
            )

    source = definition.get("source")
    if source is not None and (not isinstance(source, str) or source not in VALUE_SOURCES):
        raise AzengError(f"Unsupported source for variable '{name}' in {manifest_name}.")
    if source is not None and item_pattern is not None:
        raise AzengError(f"Source variable '{name}' in {manifest_name} cannot be a list.")
    if source is None and pattern is None and item_pattern is None:
        raise AzengError(
            f"Custom variable '{name}' in {manifest_name} must declare a pattern or item_pattern."
        )

    return TemplateVariable(
        name=name,
        placeholder=placeholder,
        description=description,
        default=default,
        pattern=pattern,
        item_pattern=item_pattern,
        source=source,
    )


def _read_expansion(
    name: str,
    definition: object,
    manifest_name: str,
    variables: dict[str, TemplateVariable],
) -> TemplateExpansion:
    if not VARIABLE_NAME_PATTERN.fullmatch(name):
        raise AzengError(f"Invalid expansion name '{name}' in {manifest_name}.")
    if not isinstance(definition, dict):
        raise AzengError(f"Expansion '{name}' in {manifest_name} must be a TOML table.")

    placeholder = _required_string(definition, "placeholder", manifest_name)
    if not PLACEHOLDER_PATTERN.fullmatch(placeholder):
        raise AzengError(f"Invalid placeholder for expansion '{name}' in {manifest_name}.")

    variable_name = _required_string(definition, "variable", manifest_name)
    variable = variables.get(variable_name)
    if variable is None or variable.item_pattern is None:
        raise AzengError(f"Expansion '{name}' in {manifest_name} must reference a list variable.")

    return TemplateExpansion(placeholder=placeholder, variable=variable_name)


def _read_conditional_files(
    raw_conditions: object,
    manifest_name: str,
    template_name: str,
    variables: dict[str, TemplateVariable],
) -> tuple[TemplateFileCondition, ...]:
    if not isinstance(raw_conditions, dict):
        raise AzengError(f"Conditional files in {manifest_name} must be a TOML table.")

    conditions = []
    for filename, definition in sorted(raw_conditions.items()):
        if (
            not isinstance(filename, str)
            or Path(filename).name != filename
            or not filename.startswith(f"{template_name}--")
            or not filename.endswith(".tmpl")
        ):
            raise AzengError(f"Invalid conditional template filename in {manifest_name}.")
        if not isinstance(definition, dict):
            raise AzengError(
                f"Condition for template file '{filename}' in {manifest_name} must be a TOML table."
            )

        variable_name = _required_string(definition, "variable", manifest_name)
        variable = variables.get(variable_name)
        value = _required_string(definition, "value", manifest_name)
        if (
            variable is None
            or variable.source is not None
            or variable.pattern is None
            or re.fullmatch(variable.pattern, value) is None
        ):
            raise AzengError(
                f"Condition for template file '{filename}' in {manifest_name} "
                "must match a configurable variable."
            )
        conditions.append(
            TemplateFileCondition(filename=filename, variable=variable_name, value=value)
        )
    return tuple(conditions)


def _required_string(document: dict[str, object], key: str, manifest_name: str) -> str:
    value = document.get(key)
    if not isinstance(value, str) or not value.strip():
        raise AzengError(f"'{key}' in {manifest_name} must be a non-empty string.")
    return value


def _resolve_variables(
    template: Template,
    project_name: str,
    package_name: str,
    supplied: Mapping[str, str],
) -> dict[str, str]:
    if any(
        not isinstance(key, str) or not VARIABLE_NAME_PATTERN.fullmatch(key) for key in supplied
    ):
        raise AzengError(
            "Template variable names must use lowercase letters, digits, or underscores."
        )
    if any(not isinstance(value, str) for value in supplied.values()):
        raise AzengError("Template variable values must be strings.")

    configurable = {variable.name for variable in template.variables if variable.source is None}
    unknown = set(supplied) - configurable
    if unknown:
        names = ", ".join(sorted(unknown))
        raise AzengError(f"Unknown or non-configurable template variable(s): {names}")

    sources = {"project_name": project_name, "package_name": package_name}
    replacements: dict[str, str] = {}
    for variable in template.variables:
        if variable.source is not None:
            value = sources[variable.source]
        else:
            value = supplied.get(variable.name, variable.default)
        if value is None:
            raise AzengError(f"Missing required template variable '{variable.name}'.")
        if not isinstance(value, str):
            raise AzengError(f"Template variable '{variable.name}' must be a string.")
        if variable.item_pattern is not None:
            items = [item.strip() for item in value.split(",")]
            if (
                not items
                or any(re.fullmatch(variable.item_pattern, item) is None for item in items)
                or len(items) != len(set(items))
            ):
                raise AzengError(
                    f"Invalid value for template variable '{variable.name}'; "
                    "provide unique comma-separated values matching the declared format."
                )
            value = ",".join(items)
        elif variable.pattern is not None and re.fullmatch(variable.pattern, value) is None:
            raise AzengError(f"Invalid value for template variable '{variable.name}'.")
        replacements[variable.placeholder] = value
    return replacements


def _render_files(
    root: Traversable,
    template: Template,
    replacements: dict[str, str],
) -> list[tuple[Path, str]]:
    rendered: list[tuple[Path, str]] = []
    prefix = f"{template.name}--"
    conditional_files = {condition.filename: condition for condition in template.conditional_files}
    variables = {variable.name: variable for variable in template.variables}

    for item in sorted(root.iterdir(), key=lambda entry: entry.name):
        if (
            not item.is_file()
            or not item.name.startswith(prefix)
            or not item.name.endswith(".tmpl")
        ):
            continue
        condition = conditional_files.get(item.name)
        if condition and replacements[variables[condition.variable].placeholder] != condition.value:
            continue
        relative_name = item.name.removesuffix(".tmpl").removeprefix(prefix)
        source_content = item.read_text(encoding="utf-8")
        used_expansions = [
            expansion for expansion in template.expansions if expansion.placeholder in relative_name
        ]
        if any(
            expansion.placeholder in source_content and expansion not in used_expansions
            for expansion in template.expansions
        ):
            raise AzengError(
                f"Template '{template.name}' uses an expansion placeholder in file content "
                "without including it in the output path."
            )

        expansion_values = {
            expansion.placeholder: replacements[
                next(
                    variable.placeholder
                    for variable in template.variables
                    if variable.name == expansion.variable
                )
            ].split(",")
            for expansion in used_expansions
        }
        contexts = (
            (
                dict(zip(expansion_values, values, strict=True))
                for values in product(*expansion_values.values())
            )
            if expansion_values
            else ({},)
        )
        for context in contexts:
            file_replacements = replacements | context
            output_path = Path(
                *(
                    _replace_placeholders(part, file_replacements)
                    for part in relative_name.split("--")
                )
            )
            if (
                output_path.is_absolute()
                or not output_path.parts
                or any(part in {".", ".."} for part in output_path.parts)
                or UNRESOLVED_PLACEHOLDER_PATTERN.search(str(output_path))
            ):
                raise AzengError(f"Template '{template.name}' contains an unsafe output path.")
            content = _replace_placeholders(source_content, file_replacements)
            if UNRESOLVED_PLACEHOLDER_PATTERN.search(content):
                raise AzengError(f"Template '{template.name}' contains an undeclared placeholder.")
            if any(existing_path == output_path for existing_path, _ in rendered):
                raise AzengError(
                    f"Template '{template.name}' renders duplicate path '{output_path}'."
                )
            rendered.append((output_path, content))

    if not rendered:
        raise AzengError(f"Template '{template.name}' does not contain any renderable files.")
    return rendered


def _replace_placeholders(value: str, replacements: dict[str, str]) -> str:
    for placeholder, replacement in replacements.items():
        value = value.replace(placeholder, replacement)
    return value
