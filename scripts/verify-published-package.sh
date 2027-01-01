#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ] || [ -z "$1" ]; then
  echo "Usage: $0 <release-tag> [release-source-directory]" >&2
  exit 2
fi

release_tag="$1"
version="${release_tag#v}"
if command -v python >/dev/null 2>&1; then
  python_command=python
elif command -v python3 >/dev/null 2>&1; then
  python_command=python3
else
  echo "Python is required to verify the published package." >&2
  exit 1
fi
release_source="${2:-}"
runner_temp="${RUNNER_TEMP:-${TMPDIR:-/tmp}}"
work_dir="$(mktemp -d "$runner_temp/azeng-release-verify.XXXXXX")"
results_file="$work_dir/results.md"
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
venv_dir="$work_dir/venv"
projects_dir="$work_dir/generated"
python_api_dir="$projects_dir/smoke-python-api"
azure_devops_api_dir="$projects_dir/smoke-python-api-azure-devops"
vm_dir="$projects_dir/smoke-vm"
bicep_dir="$projects_dir/smoke-infra-bicep"
terraform_dir="$projects_dir/smoke-infra-terraform"
template_authoring_dir="$projects_dir/custom-templates"
failure_count=0
check_count=0

if [ -z "$release_source" ]; then
  release_source="$repo_root"
fi
if [ ! -d "$release_source" ]; then
  echo "Release source directory does not exist: $release_source" >&2
  rm -rf -- "$work_dir"
  exit 2
fi
release_source="$(cd "$release_source" && pwd)"
mkdir -p "$projects_dir"

finish() {
  local exit_status=$?
  trap - EXIT

  {
    echo "## Published package verification: \`$release_tag\`"
    echo
    echo "| Check | Result | Details |"
    echo "| --- | --- | --- |"
    cat "$results_file"
  } > "$work_dir/summary.md"

  cat "$work_dir/summary.md"
  if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
    cat "$work_dir/summary.md" >> "$GITHUB_STEP_SUMMARY"
  fi

  rm -rf -- "$work_dir"
  if [ "$exit_status" -eq 0 ] && [ "$failure_count" -gt 0 ]; then
    exit_status=1
  fi
  exit "$exit_status"
}
trap finish EXIT

record_result() {
  printf '| %s | **%s** | %s |\n' "$1" "$2" "$3" >> "$results_file"
}

skip_check() {
  record_result "$1" "SKIP" "$2"
}

unavailable_tool_check() {
  local name="$1"
  local details="$2"
  if [ "${GITHUB_ACTIONS:-}" = "true" ]; then
    echo "::error::$name cannot run: $details"
    record_result "$name" "FAIL" "$details"
    failure_count=$((failure_count + 1))
  else
    skip_check "$name" "$details"
  fi
}

record_non_execution_results() {
  skip_check "Azure VM deployment" \
    "Not run to avoid Azure credentials, resource creation, and cloud costs; provider behavior is tested with a fake provider."
  skip_check "Azure Container Apps deployment" \
    "Not run to avoid Azure credentials, resource creation, and cloud costs; the deploy script is syntax-checked and generated Bicep is validated."
  skip_check "GitHub repository creation" \
    "Not run to avoid remote repository side effects; creation behavior is tested with mocked GitHub commands."
  record_result "Separate microservice template" "N/A" \
    "No separate microservice Golden Path is currently packaged; python-api is the available service starter."
}

skip_package_dependent_checks() {
  local reason="$1"
  local name
  for name in \
    "Installed-package import and location" \
    "CLI version" \
    "Golden Path catalog" \
    "Release-tagged test suite" \
    "Python API GitHub Actions scaffold" \
    "Python API Azure DevOps scaffold" \
    "VM Bicep scaffold" \
    "Bicep repository scaffold" \
    "Terraform repository scaffold" \
    "Custom template authoring scaffold" \
    "Golden Path template validation" \
    "Container Apps deploy script syntax" \
    "Install generated Python API" \
    "Generated Python API lint and format" \
    "Generated Python API tests" \
    "Generated Docker image build" \
    "Python API Bicep validation" \
    "VM Bicep validation" \
    "Bicep repository validation" \
    "Terraform formatting and validation"; do
    skip_check "$name" "$reason"
  done
}

run_check() {
  local name="$1"
  local details="$2"
  shift 2
  check_count=$((check_count + 1))
  local log_file="$work_dir/check-$check_count.log"

  echo "::group::$name"
  if "$@" >"$log_file" 2>&1; then
    cat "$log_file"
    record_result "$name" "PASS" "$details"
  else
    local status=$?
    cat "$log_file"
    echo "::error::$name failed (exit $status)."
    record_result "$name" "FAIL" "$details (exit $status)"
    failure_count=$((failure_count + 1))
  fi
  echo "::endgroup::"
}

install_released_package() {
  local attempt
  for attempt in $(seq 1 20); do
    if "$venv_dir/bin/python" -m pip install \
      "azure-platform-engineering-toolkit[dev]==${version}"; then
      return 0
    fi
    if [ "$attempt" -eq 20 ]; then
      echo "Published version ${version} is not installable from PyPI." >&2
      return 1
    fi
    echo "PyPI may still be processing ${version}; retrying in 30 seconds (attempt ${attempt}/20)." >&2
    sleep 30
  done
}

check_installed_package() {
  "$venv_dir/bin/python" -c \
    'import pathlib, sys, azeng; path = pathlib.Path(azeng.__file__).resolve(); prefix = pathlib.Path(sys.prefix).resolve(); print(f"Testing installed package: {path}"); assert prefix in path.parents, path'
}

check_cli_version() {
  local actual
  actual="$("$venv_dir/bin/azeng" version)" && [ "$actual" = "$version" ]
}

check_template_list() {
  local templates
  templates="$("$venv_dir/bin/azeng" golden-path list)" || return 1
  printf '%s\n' "$templates"
  for template in python-api azure-vm infra-bicep infra-terraform; do
    if [[ "$templates" != *"$template"* ]]; then
      echo "Missing packaged Golden Path: $template" >&2
      return 1
    fi
  done
}

check_release_tests() (
  cd "$release_source"
  "$venv_dir/bin/python" -m pytest
)

check_generate_python_api() {
  "$venv_dir/bin/azeng" golden-path generate python-api \
    --name smoke-python-api --output "$projects_dir" --no-prompt &&
    test -f "$python_api_dir/pyproject.toml" &&
    test -f "$python_api_dir/Dockerfile" &&
    test -f "$python_api_dir/tests/test_health.py" &&
    test -f "$python_api_dir/.github/workflows/ci.yml"
}

check_generate_azure_devops_api() {
  "$venv_dir/bin/azeng" golden-path generate python-api \
    --name smoke-python-api-azure-devops \
    --output "$projects_dir" \
    --var ci_provider=azure-devops \
    --no-prompt &&
    test -f "$azure_devops_api_dir/azure-pipelines.yml" &&
    test ! -e "$azure_devops_api_dir/.github/workflows/ci.yml"
}

check_generate_vm() {
  "$venv_dir/bin/azeng" infra scaffold vm \
    --name smoke-vm --output "$projects_dir" --no-prompt &&
    test -f "$vm_dir/azeng.toml" &&
    test -f "$vm_dir/infra/bicep/main.bicep" &&
    test -f "$vm_dir/infra/bicep/modules/vm.bicep" &&
    test -f "$vm_dir/infra/bicep/parameters/dev.bicepparam"
}

check_generate_bicep_repository() {
  "$venv_dir/bin/azeng" golden-path generate infra-bicep \
    --name smoke-infra-bicep --output "$projects_dir" --no-prompt &&
    test -f "$bicep_dir/infra/bicep/main.bicep" &&
    test -f "$bicep_dir/.github/workflows/ci.yml" &&
    test -f "$bicep_dir/CONTRIBUTING.md"
}

check_generate_terraform_repository() {
  "$venv_dir/bin/azeng" golden-path generate infra-terraform \
    --name smoke-infra-terraform --output "$projects_dir" --no-prompt &&
    test -f "$terraform_dir/infra/terraform/main.tf" &&
    test -f "$terraform_dir/infra/terraform/providers.tf" &&
    test -f "$terraform_dir/.github/workflows/ci.yml" &&
    test -f "$terraform_dir/CONTRIBUTING.md"
}

check_init_custom_template() {
  "$venv_dir/bin/azeng" golden-path init-template \
    --name smoke-template --output "$template_authoring_dir" &&
    test -f "$template_authoring_dir/smoke-template--manifest.toml" &&
    test -f "$template_authoring_dir/smoke-template--README.md.tmpl" &&
    test -f "$template_authoring_dir/TEMPLATE_GUIDE.md"
}

check_validate_custom_template() (
  cd "$work_dir"
  local output
  output="$("$venv_dir/bin/azeng" golden-path validate smoke-template \
    --template-dir "$template_authoring_dir" --no-prompt)" || return 1
  printf '%s\n' "$output"
  [[ "$output" == *"Template 'smoke-template' (v0.1.0) is valid."* ]] &&
    test ! -e "$work_dir/validation-project"
)

check_aca_deploy_script_syntax() {
  bash -n "$python_api_dir/scripts/azure/deploy.sh"
}

install_generated_api() (
  cd "$python_api_dir"
  "$venv_dir/bin/python" -m pip install -e ".[dev]"
)

lint_generated_api() (
  cd "$python_api_dir"
  "$venv_dir/bin/ruff" check . &&
    "$venv_dir/bin/ruff" format --check .
)

test_generated_api() (
  cd "$python_api_dir"
  "$venv_dir/bin/python" -m pytest
)

build_generated_api_container() {
  docker build --tag azeng-published-package-smoke "$python_api_dir"
}

validate_python_api_bicep() (
  cd "$python_api_dir"
  az bicep build --file infra/bicep/foundation.bicep &&
    az bicep lint --file infra/bicep/foundation.bicep &&
    az bicep build --file infra/bicep/app.bicep &&
    az bicep lint --file infra/bicep/app.bicep || return 1
  local parameters
  for parameters in infra/bicep/parameters/*/*.bicepparam; do
    az bicep build-params --file "$parameters" --stdout >/dev/null || return 1
  done
)

validate_vm_bicep() (
  cd "$vm_dir"
  az bicep build --file infra/bicep/main.bicep &&
    az bicep lint --file infra/bicep/main.bicep &&
    az bicep build --file infra/bicep/modules/vm.bicep &&
    az bicep lint --file infra/bicep/modules/vm.bicep || return 1
  local parameters
  for parameters in infra/bicep/parameters/*.bicepparam; do
    az bicep build-params --file "$parameters" --stdout >/dev/null || return 1
  done
)

validate_standalone_bicep() (
  cd "$bicep_dir"
  az bicep build --file infra/bicep/main.bicep &&
    az bicep lint --file infra/bicep/main.bicep
)

validate_terraform() (
  cd "$terraform_dir/infra/terraform"
  terraform fmt -check -recursive &&
    terraform init -backend=false -input=false -no-color &&
    terraform validate -no-color
)

run_check "Create isolated verification environment" \
  "Create a clean virtual environment." "$python_command" -m venv "$venv_dir"
if [ ! -x "$venv_dir/bin/python" ]; then
  skip_check "Install released package" "Virtual environment creation failed."
  skip_package_dependent_checks "Virtual environment creation failed."
  record_non_execution_results
  exit 1
fi

run_check "Install exact PyPI release" \
  "Installs version $version with development test tools." install_released_package
if [ ! -x "$venv_dir/bin/azeng" ]; then
  skip_package_dependent_checks "Package installation failed."
  record_non_execution_results
  exit 1
fi

run_check "Installed-package import and location" \
  "Confirms azeng imports from the clean virtual environment." check_installed_package
run_check "CLI version" "Confirms the installed CLI reports $version." check_cli_version
run_check "Golden Path catalog" \
  "Confirms all packaged templates are discoverable." check_template_list
run_check "Release-tagged test suite" \
  "Runs tests from the selected release source against the installed package." check_release_tests

run_check "Python API GitHub Actions scaffold" \
  "Generates the Python API with its default GitHub Actions workflow." check_generate_python_api
run_check "Python API Azure DevOps scaffold" \
  "Generates the Python API with its Azure DevOps pipeline variant." check_generate_azure_devops_api
run_check "VM Bicep scaffold" \
  "Generates VM infrastructure files without Azure credentials or deployment." check_generate_vm
run_check "Bicep repository scaffold" \
  "Generates the local Bicep repository template without creating a GitHub repo." check_generate_bicep_repository
run_check "Terraform repository scaffold" \
  "Generates the local Terraform repository template without creating a GitHub repo." check_generate_terraform_repository
run_check "Custom template authoring scaffold" \
  "Creates the manifest, starter template, and authoring guide." check_init_custom_template
if [ -d "$template_authoring_dir" ]; then
  run_check "Golden Path template validation" \
    "Validates an authored template without creating a project." check_validate_custom_template
else
  skip_check "Golden Path template validation" "Custom template authoring scaffold generation failed."
fi

if [ -d "$python_api_dir" ]; then
  run_check "Container Apps deploy script syntax" \
    "Checks the generated Azure deployment script without running Azure commands." check_aca_deploy_script_syntax
  run_check "Install generated Python API" \
    "Installs the generated project's development dependencies." install_generated_api
  run_check "Generated Python API lint and format" \
    "Runs Ruff lint and format checks." lint_generated_api
  run_check "Generated Python API tests" \
    "Runs the generated project's pytest suite." test_generated_api
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    run_check "Generated Docker image build" \
      "Builds the container locally; does not push or deploy it." build_generated_api_container
  else
    unavailable_tool_check "Generated Docker image build" \
      "Docker or its daemon is unavailable."
  fi
else
  skip_check "Container Apps deploy script syntax" "Python API generation failed."
  skip_check "Install generated Python API" "Python API generation failed."
  skip_check "Generated Python API lint and format" "Python API generation failed."
  skip_check "Generated Python API tests" "Python API generation failed."
  skip_check "Generated Docker image build" "Python API generation failed."
fi

if command -v az >/dev/null 2>&1; then
  if [ -d "$python_api_dir" ]; then
    run_check "Python API Bicep validation" \
      "Builds and lints app/foundation Bicep and parameter files." validate_python_api_bicep
  else
    skip_check "Python API Bicep validation" "Python API generation failed."
  fi
  if [ -d "$vm_dir" ]; then
    run_check "VM Bicep validation" \
      "Builds and lints VM Bicep modules and parameter files." validate_vm_bicep
  else
    skip_check "VM Bicep validation" "VM scaffold generation failed."
  fi
  if [ -d "$bicep_dir" ]; then
    run_check "Bicep repository validation" \
      "Builds and lints the generated infrastructure Bicep entry point." validate_standalone_bicep
  else
    skip_check "Bicep repository validation" "Bicep repository generation failed."
  fi
else
  unavailable_tool_check "Python API Bicep validation" "Azure CLI is unavailable."
  unavailable_tool_check "VM Bicep validation" "Azure CLI is unavailable."
  unavailable_tool_check "Bicep repository validation" "Azure CLI is unavailable."
fi

if command -v terraform >/dev/null 2>&1; then
  if [ -d "$terraform_dir" ]; then
    run_check "Terraform formatting and validation" \
      "Runs fmt, backend-free init, and validate without Azure credentials." validate_terraform
  else
    skip_check "Terraform formatting and validation" "Terraform scaffold generation failed."
  fi
else
  unavailable_tool_check "Terraform formatting and validation" "Terraform is unavailable."
fi

record_non_execution_results
