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

## Phase 2: Golden Path Generator — Implemented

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
   tests, Docker image build and Bicep validation.
4. **Implemented:** versioned TOML manifests drive template discovery and declare
   supported variables; the Python API exposes a validated project description
   override through `--var`.
5. **Implemented:** toolkit CI generates, installs, lints and tests the
   generated project, validates its Bicep, and builds its container. Hosted
   GitHub Actions CI passes.
6. **Implemented:** optional Azure Container Apps path using pinned AVM modules,
   environment-specific parameters and naming, an ACR image build,
   managed-identity image pulls, Azure Monitor observability, and Azure CLI
   what-if plus explicit deployment confirmation. User-confirmed deployment
   smoke test completed.
7. **Implemented initial slice:** standalone VM Bicep scaffolding and
   `azeng create vm`, with environment parameter files, a pinned AVM, generated
   Bicep CI, Azure CLI subscription discovery, what-if, and confirmation. Bicep
   compilation/lint and generated parameter validation pass locally. Windows
   Azure CLI launch handling and a live VM deployment smoke test were
   user-confirmed.
8. **Implemented:** generated Python API CI can target GitHub Actions (default)
   or Azure DevOps. Users configure the agent image or self-hosted pool; both
   pipelines lint, format, test, build the image, and validate Bicep without
   pushing an image or deploying resources.

Phase 2 is complete for the current Python API and initial VM Golden Paths. The
Container Apps and VM paths are initial deployment capabilities, not claims
that all resources or hosting models are supported. Terraform, App Service,
SQL Database, additional workload templates, organization customization, and
expanded infrastructure/security/observability patterns remain future work.

Release notes for Golden Path features and breaking changes are maintained in
`CHANGELOG.md`.

## Phase 3: Extensible Template Catalog — In Progress

- **Implemented initial slice:** discover and generate manifest-driven templates
  from built-in resources or additional team/community directories.
- **Implemented:** `azeng golden-path init-template` scaffolds starter files and
  an authoring guide without overwriting existing template files.
- **Implemented:** `azeng golden-path validate` checks manifest variables and
  rendered files without creating a project directory.
- Configure directories in `~/.config/azeng/config.toml`, through
  `AZENG_GOLDEN_PATHS_TEMPLATE_DIRS`, or per command with `--template-dir`.
- Preserve the existing manifest validation and rendering contract across all
  sources; reject duplicate template names.
- **Remaining:** organization defaults/overlays, remote catalog distribution,
  and a documented compatibility and versioning policy for template authors.

## v1.0 Target: CLI-first Internal Developer Platform — Planned

The first stable release will provide a reproducible self-service foundation,
not a full web portal:

- Stable, documented manifest and template compatibility contract.
- Built-in, local and pinned remote catalogs, with organization defaults.
- A single project-factory command to select, configure and generate a Golden
  Path repository.
- Production-oriented Python API and infrastructure paths, with opt-in GitHub
  repository creation and generated CI validation.
- Explicit preview and approval for cloud-changing operations; project
  generation and validation remain usable without Azure credentials.

A custom portal, SSO, additional languages/workloads, and broad environment
lifecycle management are out of scope for v1.0. Future web or Backstage
integrations should reuse the same catalog and generation services.

## Phase 4: Azure DevOps Toolkit

Reusable YAML, pipeline configuration analysis, failure classification, flaky test
analytics and Azure DevOps API integration.

## Phase 5: Infrastructure Automation

Terraform modules, Bicep templates, environment configuration, inventory, drift
detection, validation and planning reports.

## Phase 6: Security and Governance

Configurable Azure assessments, Policy analysis, severity findings and reports.

## Phase 7: Cloud Operations

Azure resource health, AKS readiness, Azure Monitor and Log Analytics insights.

## Phase 8: Agentic AI

Optional troubleshooting and remediation agents, RAG documentation and provider
abstractions for Azure AI services.

## Phase 9: Ecosystem Integrations

Web interface, Backstage integration, plugins and community-provided modules.
