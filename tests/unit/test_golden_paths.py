from pathlib import Path

import pytest
from typer.testing import CliRunner

from azeng.cli import app
from azeng.core.exceptions import AzengError
from azeng.modules.golden_paths.generator import generate_project

runner = CliRunner()


def test_list_templates():
    result = runner.invoke(app, ["golden-path", "list"])

    assert result.exit_code == 0
    assert "python-api" in result.stdout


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
