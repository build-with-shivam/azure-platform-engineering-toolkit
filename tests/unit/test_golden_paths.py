from pathlib import Path

import pytest
from typer.testing import CliRunner

from azeng.cli import app
from azeng.core.exceptions import AzengError
from azeng.modules.golden_paths.generator import discover_templates, generate_project

runner = CliRunner()


def test_list_templates():
    result = runner.invoke(app, ["golden-path", "list"])

    assert result.exit_code == 0
    assert "python-api" in result.stdout
    assert "v1.0.0" in result.stdout
    assert "description" in result.stdout


def test_generate_python_api_project(tmp_path: Path):
    result = runner.invoke(
        app,
        [
            "golden-path",
            "generate",
            "python-api",
            "--name",
            "Inventory_API",
            "--output",
            str(tmp_path),
        ],
    )

    project = tmp_path / "inventory-api"
    assert result.exit_code == 0
    assert (project / "src/inventory_api/main.py").is_file()
    assert (project / "src/inventory_api/config.py").is_file()
    assert (project / "src/inventory_api/logging_config.py").is_file()
    assert (project / "tests/test_health.py").is_file()
    assert (project / "Dockerfile").is_file()
    assert (project / ".github/workflows/ci.yml").is_file()
    assert "inventory_api.main:app" in (project / "Dockerfile").read_text(encoding="utf-8")
    workflow = (project / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "ruff check ." in workflow
    assert "pytest" in workflow
    assert "docker build" in workflow
    for generated_file in project.rglob("*"):
        if generated_file.is_file():
            contents = generated_file.read_text(encoding="utf-8")
            assert "__PROJECT_NAME__" not in contents
            assert "__PACKAGE_NAME__" not in contents
            assert "__DESCRIPTION__" not in contents


def test_generate_supports_manifest_declared_variables(tmp_path: Path):
    result = runner.invoke(
        app,
        [
            "golden-path",
            "generate",
            "python-api",
            "--name",
            "inventory-api",
            "--output",
            str(tmp_path),
            "--var",
            "description=Inventory management service",
        ],
    )

    project = tmp_path / "inventory-api"
    assert result.exit_code == 0
    assert 'description = "Inventory management service"' in (project / "pyproject.toml").read_text(
        encoding="utf-8"
    )
    assert 'description="Inventory management service"' in (
        project / "src/inventory_api/main.py"
    ).read_text(encoding="utf-8")
    assert "Inventory management service" in (project / "README.md").read_text(encoding="utf-8")


def test_generate_rejects_duplicate_cli_variables(tmp_path: Path):
    result = runner.invoke(
        app,
        [
            "golden-path",
            "generate",
            "python-api",
            "--name",
            "inventory-api",
            "--output",
            str(tmp_path),
            "--var",
            "description=First value",
            "--var",
            "description=Second value",
        ],
    )

    assert result.exit_code != 0
    assert "provided more than once" in result.output


def test_generation_rejects_unknown_template_variables(tmp_path: Path):
    with pytest.raises(AzengError, match="Unknown or non-configurable"):
        generate_project(
            "python-api",
            "sample-api",
            tmp_path,
            variables={"unknown": "value"},
        )


def test_generation_rejects_invalid_template_variable_values(tmp_path: Path):
    with pytest.raises(AzengError, match="Invalid value for template variable"):
        generate_project(
            "python-api",
            "sample-api",
            tmp_path,
            variables={"description": 'Unsafe "description"'},
        )


def test_discovery_rejects_unsupported_manifest_schema(tmp_path: Path):
    (tmp_path / "example--manifest.toml").write_text("schema_version = 2\n", encoding="utf-8")

    with pytest.raises(AzengError, match="Unsupported schema_version"):
        discover_templates(tmp_path)


def test_generation_does_not_overwrite_existing_destination(tmp_path: Path):
    destination = tmp_path / "orders-api"
    destination.mkdir()
    marker = destination / "keep.txt"
    marker.write_text("keep", encoding="utf-8")

    with pytest.raises(AzengError, match="already exists"):
        generate_project("python-api", "orders-api", tmp_path)

    assert marker.read_text(encoding="utf-8") == "keep"


@pytest.mark.parametrize(
    "name",
    ["../outside", "-invalid", "invalid name", "trailing-", "trailing_"],
)
def test_generation_rejects_unsafe_project_names(tmp_path: Path, name: str):
    with pytest.raises(AzengError, match="Project name"):
        generate_project("python-api", name, tmp_path)


def test_generation_rejects_unknown_template(tmp_path: Path):
    with pytest.raises(AzengError, match="Unknown template"):
        generate_project("unknown", "sample-api", tmp_path)


def test_generation_reports_output_path_that_is_a_file(tmp_path: Path):
    output = tmp_path / "not-a-directory"
    output.write_text("file", encoding="utf-8")

    with pytest.raises(AzengError, match="Could not create output directory"):
        generate_project("python-api", "sample-api", output)
