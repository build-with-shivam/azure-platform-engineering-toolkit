# Development Roadmap

## Phase 1: Foundation and CLI Framework — Implemented

- Python package and `azeng` entry point
- Modular source layout
- Effective TOML configuration and environment overrides
- Logging and application exceptions
- `version`, `info`, `config show` and `doctor`
- Pytest suite and Ruff checks
- GitHub Actions CI
- Open-source governance and documentation

## Phase 2: Golden Path Generator — In progress

### Baseline inspection

The `python-api` template is discovered from packaged template files and rendered
by the shared generator. At the start of this milestone it provided a `src/`
layout, a basic FastAPI `/health` endpoint, one endpoint test, a Dockerfile,
Python dependency metadata, local setup documentation, and generator tests.
Repository CI only ran Ruff and the toolkit test suite.

### Initial gaps and proposed milestone

The identified gaps were readiness, application configuration/environment
handling, structured request logging, consistent error handling, generated
project lint/format tooling and generated-project CI. Toolkit CI also needed to
build and validate an actual generated application.

The implementation sequence and current status are:

1. **Implemented:** generated settings, JSON request/error logging, readiness
   and health endpoints, consistent HTTP errors, with focused tests.
2. **Implemented:** generated-project Ruff tooling and local development docs.
3. **Implemented:** generated GitHub Actions workflow for lint, formatting,
   tests and a Docker image build.
4. **Implemented:** versioned TOML manifests drive template discovery and declare
   supported variables; the Python API exposes a validated project description
   override through `--var`.
5. **In progress:** toolkit CI now generates, installs, lints, tests and builds
   the generated project. Local generation, lint, formatting, tests and workflow
   YAML parsing pass; the local Docker daemon was unavailable, so the container
   build and new hosted CI job still need execution.
6. **In progress:** add an opt-in Azure Container Apps path using pinned AVM
   modules, environment-specific parameters and naming, an ACR image build,
   managed-identity image pulls, Azure Monitor observability, and Azure CLI
   what-if plus explicit deployment confirmation. Generated-project Bicep and
   parameter-file validation, shell syntax, and API tests pass locally. Cloud
   deployment still requires a user subscription and credentials and has not
   been run here.
7. **Implemented initial slice:** standalone VM Bicep scaffolding and
   `azeng create vm`, with environment parameter files, a pinned AVM, generated
   Bicep CI, Azure CLI subscription discovery, what-if, and confirmation. Bicep
   compilation/lint and generated parameter validation pass locally; no live VM
   deployment was performed.

Phase 2 remains in progress until the generated container build and CI validation
pass. The Container Apps and VM paths are initial deployment capabilities, not
claims that all resources or hosting models are supported. Terraform, App
Service, SQL Database, additional workload templates, organization
customization, and expanded infrastructure/security/observability patterns
remain future work.

Phase 2 will also introduce maintained release notes in `CHANGELOG.md` for every
published Golden Path feature and breaking change.

## Phase 3: Azure DevOps Toolkit

Reusable YAML, pipeline configuration analysis, failure classification, flaky test
analytics and Azure DevOps API integration.

## Phase 4: Infrastructure Automation

Terraform modules, Bicep templates, environment configuration, inventory, drift
detection, validation and planning reports.

## Phase 5: Security and Governance

Configurable Azure assessments, Policy analysis, severity findings and reports.

## Phase 6: Cloud Operations

Azure resource health, AKS readiness, Azure Monitor and Log Analytics insights.

## Phase 7: Agentic AI

Optional troubleshooting and remediation agents, RAG documentation and provider
abstractions for Azure AI services.

## Phase 8: Ecosystem Integrations

Web interface, Backstage integration, plugins and community-provided modules.
