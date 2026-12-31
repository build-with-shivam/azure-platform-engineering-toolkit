from pathlib import Path

import pytest
from typer.testing import CliRunner

from azeng.cli import app
from azeng.commands.golden_paths import _prompt_variables
from azeng.core.exceptions import AzengError, ConfigurationError
from azeng.modules.golden_paths.generator import discover_templates, generate_project

runner = CliRunner()


def test_list_templates():
    result = runner.invoke(app, ["golden-path", "list"])

    assert result.exit_code == 0
    assert "python-api" in result.stdout
    assert "v1.2.0" in result.stdout
    assert "description" in result.stdout
    assert "environments" in result.stdout


def test_list_and_generate_custom_template_directory(tmp_path: Path, monkeypatch):
    template_dir = tmp_path / "team-templates"
    _write_custom_template(template_dir, "internal-service")
    monkeypatch.setattr("azeng.core.config.DEFAULT_CONFIG_PATH", tmp_path / "missing.toml")

    listed = runner.invoke(
        app,
        ["golden-path", "list", "--template-dir", str(template_dir)],
    )
    generated = runner.invoke(
        app,
        [
            "golden-path",
            "generate",
            "internal-service",
            "--name",
            "Orders_Service",
            "--output",
            str(tmp_path),
            "--template-dir",
            str(template_dir),
            "--no-prompt",
        ],
    )

    assert listed.exit_code == 0
    assert "internal-service (v1.0.0) - Team-owned service starter." in listed.stdout
    assert generated.exit_code == 0
    assert (tmp_path / "orders-service/README.md").read_text(encoding="utf-8") == (
        "# orders-service\n"
    )


def test_validate_custom_template_without_writing_project(tmp_path: Path, monkeypatch):
    template_dir = tmp_path / "team-templates"
    _write_custom_template(template_dir, "internal-service")
    monkeypatch.setattr("azeng.core.config.DEFAULT_CONFIG_PATH", tmp_path / "missing.toml")

    result = runner.invoke(
        app,
        [
            "golden-path",
            "validate",
            "internal-service",
            "--name",
            "Orders_Service",
            "--template-dir",
            str(template_dir),
            "--no-prompt",
        ],
    )

    assert result.exit_code == 0
    assert "Template 'internal-service' (v1.0.0) is valid." in result.stdout
    assert not (tmp_path / "orders-service").exists()


def test_validate_rejects_undeclared_template_placeholders(tmp_path: Path, monkeypatch):
    template_dir = tmp_path / "team-templates"
    _write_custom_template(template_dir, "internal-service")
    monkeypatch.setattr("azeng.core.config.DEFAULT_CONFIG_PATH", tmp_path / "missing.toml")
    (template_dir / "internal-service--README.md.tmpl").write_text(
        "# __PROJECT_NAME__\n__UNDECLARED__\n",
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        [
            "golden-path",
            "validate",
            "internal-service",
            "--template-dir",
            str(template_dir),
            "--no-prompt",
        ],
    )

    assert result.exit_code == 1
    assert isinstance(result.exception, AzengError)
    assert "undeclared placeholder" in str(result.exception).lower()
    assert not (tmp_path / "validation-project").exists()


def test_init_template_creates_authoring_starter_and_catalog_guide(tmp_path: Path):
    result = runner.invoke(
        app,
        [
            "golden-path",
            "init-template",
            "--name",
            "internal-service",
            "--output",
            str(tmp_path),
        ],
    )

    manifest = tmp_path / "internal-service--manifest.toml"
    template_file = tmp_path / "internal-service--README.md.tmpl"
    guide = tmp_path / "TEMPLATE_GUIDE.md"
    assert result.exit_code == 0
    assert manifest.is_file()
    assert 'name = "internal-service"' in manifest.read_text(encoding="utf-8")
    assert template_file.is_file()
    assert "__PROJECT_NAME__" in template_file.read_text(encoding="utf-8")
    assert guide.is_file()
    guide_content = guide.read_text(encoding="utf-8")
    assert "azeng golden-path list --template-dir ." in guide_content

    second_template = runner.invoke(
        app,
        [
            "golden-path",
            "init-template",
            "--name",
            "shared-library",
            "--output",
            str(tmp_path),
        ],
    )

    listed = runner.invoke(
        app,
        ["golden-path", "list", "--template-dir", str(tmp_path)],
    )
    generated = runner.invoke(
        app,
        [
            "golden-path",
            "generate",
            "internal-service",
            "--name",
            "orders",
            "--output",
            str(tmp_path / "generated"),
            "--template-dir",
            str(tmp_path),
            "--no-prompt",
        ],
    )

    assert second_template.exit_code == 0
    assert guide.read_text(encoding="utf-8") == guide_content
    assert listed.exit_code == 0
    assert "internal-service (v0.1.0)" in listed.stdout
    assert "shared-library (v0.1.0)" in listed.stdout
    assert generated.exit_code == 0
    assert (tmp_path / "generated/orders/README.md").read_text(encoding="utf-8") == (
        "# orders\n\nTODO: Describe this service.\n"
    )


def test_init_template_refuses_to_overwrite_existing_files(tmp_path: Path):
    manifest = tmp_path / "internal-service--manifest.toml"
    manifest.write_text("keep", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "golden-path",
            "init-template",
            "--name",
            "internal-service",
            "--output",
            str(tmp_path),
        ],
    )

    assert result.exit_code == 1
    assert "Refusing to overwrite" in str(result.exception)
    assert manifest.read_text(encoding="utf-8") == "keep"


def test_custom_template_directories_can_be_configured(tmp_path: Path, monkeypatch):
    template_dir = tmp_path / "team-templates"
    _write_custom_template(template_dir, "internal-service")
    config_file = tmp_path / "config.toml"
    config_file.write_text(
        f'[golden_paths]\ntemplate_dirs = ["{template_dir}"]\n',
        encoding="utf-8",
    )
    monkeypatch.setattr("azeng.core.config.DEFAULT_CONFIG_PATH", config_file)

    result = runner.invoke(app, ["golden-path", "list"])

    assert result.exit_code == 0
    assert "internal-service (v1.0.0)" in result.stdout


def test_custom_template_directory_must_exist(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("azeng.core.config.DEFAULT_CONFIG_PATH", tmp_path / "missing.toml")
    result = runner.invoke(
        app,
        ["golden-path", "list", "--template-dir", str(tmp_path / "missing")],
    )

    assert result.exit_code == 1
    assert isinstance(result.exception, ConfigurationError)
    assert "Template directory does not exist" in str(result.exception)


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
    assert (project / "tests/test_telemetry.py").is_file()
    assert (project / "Dockerfile").is_file()
    assert (project / ".github/workflows/ci.yml").is_file()
    assert (project / "infra/bicep/foundation.bicep").is_file()
    assert (project / "infra/bicep/app.bicep").is_file()
    assert (project / "infra/bicep/environments.txt").read_text(encoding="utf-8").strip() == "dev"
    assert (project / "infra/bicep/parameters/dev/foundation.bicepparam").is_file()
    assert (project / "infra/bicep/parameters/dev/app.bicepparam").is_file()
    assert (project / "scripts/azure/deploy.sh").is_file()
    assert not (project / "azure-pipelines.yml").exists()
    assert "inventory_api.main:app" in (project / "Dockerfile").read_text(encoding="utf-8")
    foundation = (project / "infra/bicep/foundation.bicep").read_text(encoding="utf-8")
    app_template = (project / "infra/bicep/app.bicep").read_text(encoding="utf-8")
    deploy_script = (project / "scripts/azure/deploy.sh").read_text(encoding="utf-8")
    assert "avm/res/container-registry/registry:0.13.0" in foundation
    assert "avm/res/app/managed-environment:0.17.0" in foundation
    assert "avm/res/managed-identity/user-assigned-identity:0.6.0" in foundation
    assert "avm/res/operational-insights/workspace:0.16.0" in foundation
    assert "avm/res/insights/component:0.8.0" in foundation
    assert "avm/res/app/container-app:0.23.0" in app_template
    assert "acrAdminUserEnabled: false" in foundation
    assert "environmentName" in foundation
    assert "resourceTags = union(tags" in foundation
    assert foundation.count("tags: resourceTags") == 5
    assert "Microsoft.Insights/diagnosticSettings" in foundation
    assert "categoryGroup: 'allLogs'" in foundation
    assert "Monitoring Metrics Publisher" in foundation
    assert "registryPullRoleAssignment" in app_template
    assert "environmentName" in app_template
    assert "var appName = 'app-${take(workloadSlug, 9)}-${take(environmentSlug, 3)}-" in (
        app_template
    )
    assert "tags: resourceTags" in app_template
    assert "APPLICATIONINSIGHTS_CONNECTION_STRING" in app_template
    assert "AZURE_CLIENT_ID" in app_template
    assert "OTEL_SERVICE_NAME" in app_template
    assert "OTEL_RESOURCE_ATTRIBUTES" in app_template
    pyproject = (project / "pyproject.toml").read_text(encoding="utf-8")
    assert "azure-identity>=1.15,<2.0" in pyproject
    assert "microsoft-opentelemetry>=1.6,<2.0" in pyproject
    assert "what-if" in deploy_script
    assert "az acr build" in deploy_script
    assert "az account set --subscription" in deploy_script
    assert "--environment" in deploy_script
    workflow = (project / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "runs-on: ubuntu-latest" in workflow
    assert "ruff check ." in workflow
    assert "pytest" in workflow
    assert "docker build" in workflow
    assert "az bicep build" in workflow
    assert "az bicep lint" in workflow
    assert "az bicep build-params" in workflow
    for generated_file in project.rglob("*"):
        if generated_file.is_file():
            contents = generated_file.read_text(encoding="utf-8")
            assert "__PROJECT_NAME__" not in contents
            assert "__PACKAGE_NAME__" not in contents
            assert "__DESCRIPTION__" not in contents
            assert "__PURPOSE__" not in contents
            assert "__ENVIRONMENTS__" not in contents
            assert "__ENVIRONMENT__" not in contents


def test_generate_python_api_with_azure_devops_pipeline(tmp_path: Path):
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
            "ci_provider=azure-devops",
            "--var",
            "ci_agent=Private Linux Pool",
        ],
    )

    project = tmp_path / "inventory-api"
    pipeline = (project / "azure-pipelines.yml").read_text(encoding="utf-8")
    assert result.exit_code == 0
    assert (project / "azure-pipelines.yml").is_file()
    assert not (project / ".github/workflows/ci.yml").exists()
    assert "default: Private Linux Pool" in pipeline
    assert "startsWith(parameters.agent, 'ubuntu-')" in pipeline
    assert "name: ${{ parameters.agent }}" in pipeline
    assert "ruff check ." in pipeline
    assert "ruff format --check ." in pipeline
    assert "pytest" in pipeline
    assert "docker build --tag inventory-api ." in pipeline
    assert "az bicep lint" in pipeline


def test_generate_rejects_unsupported_ci_provider(tmp_path: Path):
    with pytest.raises(AzengError, match="Invalid value for template variable 'ci_provider'"):
        generate_project(
            "python-api",
            "inventory-api",
            tmp_path,
            variables={"ci_provider": "unsupported"},
        )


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


def test_generate_creates_environment_parameter_files(tmp_path: Path):
    result = runner.invoke(
        app,
        [
            "golden-path",
            "generate",
            "python-api",
            "--name",
            "payments-api",
            "--output",
            str(tmp_path),
            "--var",
            "purpose=Payments processing API",
            "--var",
            "environments=dev, staging, prod",
        ],
    )

    project = tmp_path / "payments-api"
    assert result.exit_code == 0
    assert (project / "infra/bicep/environments.txt").read_text(
        encoding="utf-8"
    ).strip() == "dev,staging,prod"
    for environment in ("dev", "staging", "prod"):
        foundation_parameters = (
            project / f"infra/bicep/parameters/{environment}/foundation.bicepparam"
        ).read_text(encoding="utf-8")
        app_parameters = (
            project / f"infra/bicep/parameters/{environment}/app.bicepparam"
        ).read_text(encoding="utf-8")
        assert f"param environmentName = '{environment}'" in foundation_parameters
        assert f"param environmentName = '{environment}'" in app_parameters
        assert "param purpose = 'Payments processing API'" in foundation_parameters


def test_generation_rejects_duplicate_environment_names(tmp_path: Path):
    with pytest.raises(AzengError, match="unique comma-separated values"):
        generate_project(
            "python-api",
            "payments-api",
            tmp_path,
            variables={"environments": "dev,dev"},
        )


def test_prompt_variables_uses_defaults_and_preserves_supplied_values(monkeypatch):
    template = next(item for item in discover_templates() if item.name == "python-api")
    prompts = []

    def prompt(message, **kwargs):
        prompts.append(message)
        return kwargs["default"]

    monkeypatch.setattr("azeng.commands.golden_paths.typer.prompt", prompt)
    values = _prompt_variables(template, {"purpose": "Payments processing API"})

    assert values["purpose"] == "Payments processing API"
    assert values["environments"] == "dev"
    assert "purpose" not in prompts[0].lower()
    assert "CI provider: github-actions (default) or azure-devops." in prompts
    assert "Agent image (for example ubuntu-latest) or self-hosted pool/runner label." in prompts
    assert len(prompts) == 4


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


def test_discovery_rejects_duplicate_template_names(tmp_path: Path):
    _write_custom_template(tmp_path, "python-api")

    with pytest.raises(AzengError, match="unique template names"):
        discover_templates(additional_roots=(tmp_path,))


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


def _write_custom_template(root: Path, name: str) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / f"{name}--manifest.toml").write_text(
        f'''schema_version = 1
name = "{name}"
version = "1.0.0"
description = "Team-owned service starter."

[variables.project_name]
placeholder = "__PROJECT_NAME__"
description = "Normalized project name."
pattern = "^[a-z][a-z0-9-]{{0,62}}$"
source = "project_name"
''',
        encoding="utf-8",
    )
    (root / f"{name}--README.md.tmpl").write_text(
        "# __PROJECT_NAME__\n",
        encoding="utf-8",
    )
