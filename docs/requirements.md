# Requirements

## 1. Project vision and problem statement

Azure platform engineering teams repeatedly recreate repository scaffolding,
pipeline conventions, infrastructure patterns, governance checks and operational
runbooks. The Azure Platform Engineering Toolkit provides a shared, Azure-first,
extensible CLI and Python library foundation for standardizing those workflows.
The toolkit prioritizes reusable modules, explainable results, secure defaults
and human approval for consequential actions.

## 2. Target audience and use cases

Primary users are platform engineers, Azure architects, Azure DevOps engineers,
cloud infrastructure engineers, DevOps engineers, SREs and cloud operations teams.
Use cases include golden-path generation, pipeline reliability analysis,
Terraform/Bicep automation, Azure resource assessments, operational diagnostics
and optional AI-assisted troubleshooting.

## 3. Functional requirements

### Module 1: Golden Path Generator

- Generate repository structures for services, APIs, Azure Functions, AKS and
  infrastructure projects.
- Generate Dockerfiles, Helm, Kubernetes, Terraform, Bicep and CI/CD starters.
- Support project and template customization and future template versioning.

### Module 2: Azure DevOps Toolkit

- Provide reusable pipeline templates and configuration analysis.
- Analyze template dependencies, failures, tests and deployment health.
- Detect flaky tests and produce explainable retry and governance recommendations.
- Integrate with Azure DevOps APIs in later phases.

### Module 3: Infrastructure Automation

- Package reusable Terraform modules and Bicep templates.
- Support environment configuration, resource discovery and drift reporting.
- Validate configuration and deployment plans without coupling to one IaC format.

### Module 4: Security and Governance

- Assess managed identity, public access, storage, disks, networks and Policy.
- Categorize findings as informational, warning or critical.
- Explain evidence and remediation guidance.
- Export reports and perform read-only assessments only.

### Module 5: Cloud Operations

- Assess resource health, AKS readiness and Azure Monitor/Log Analytics signals.
- Produce operational, cost, utilization, reliability and performance insights.

### Module 6: Agentic AI

- Provide troubleshooting, IaC review, pipeline remediation and documentation agents.
- Keep AI optional and isolate it behind provider interfaces.
- Require human approval for any infrastructure or production modification.

## 4. Non-functional requirements

- Python 3.11+ and installable through standard Python packaging.
- Modular, testable code following SOLID principles and dependency injection.
- Cross-platform CLI behavior on Windows, macOS and Linux.
- Structured, configurable logging and consistent exceptions.
- Fast, deterministic unit tests using mocks or test doubles.
- Clear Markdown documentation and machine-readable configuration.
- Semantic versioning and conventional commit conventions.

## 5. Technical architecture

The initial implementation uses Typer for the CLI, setuptools for packaging,
TOML for configuration, Python logging and Pytest. Azure SDK dependencies are
not required for Phase 1. Modules remain independent of core CLI behavior and
Azure integrations live behind interfaces in later phases.

## 6. Security and authentication principles

- Use Microsoft Entra ID and Azure credential chains when Azure access is added.
- Prefer managed identity in supported Azure environments.
- Read-only behavior is the default.
- No credentials or subscription identifiers are stored in source or examples.
- Secrets are excluded from effective configuration output.
- Destructive operations require explicit confirmation and human approval.
- Assessments never modify Azure resources automatically.

## 7. CLI design and command conventions

The CLI is named `azeng`. Commands are registered through small command modules,
not a monolithic dispatcher. Human-readable output is default. `--help` documents
commands and options. Errors use a non-zero exit code and an actionable message.

Phase 1 commands:

- `azeng version`
- `azeng info`
- `azeng config show [--config PATH]`
- `azeng doctor`

## 8. Open-source governance

The project uses MIT licensing, contribution and conduct guidelines, security
disclosure instructions, issue and pull request templates, semantic versioning,
conventional commits and automated CI.

## 9. Development roadmap

See [roadmap.md](roadmap.md).

## 10. Phase acceptance criteria

### Phase 1

- Editable installation is successful.
- `azeng --help` and all Phase 1 commands work.
- Effective configuration is loaded safely and overrides are documented.
- Python is required; optional tools produce warnings.
- Unit and integration tests pass.
- Ruff lint and format checks pass.
- GitHub Actions validates pull requests targeting `main` and pushes to `main`.
- No Azure resources are accessed or modified.

### Phase 2

- Users can discover and generate supported Golden Path templates from the CLI.
- Generated project names and output locations are validated.
- Generation never overwrites an existing destination.
- The generated starter contains usable source, tests and run instructions.
- Built-in templates are included in installed package distributions.
- Tests cover generated content, invalid input and destination conflicts.
- Python API CI provider is configurable between GitHub Actions and Azure
  DevOps, with an agent/host input and a safe hosted default.
- Generated CI runs lint, formatting, tests, container build, and Bicep
  validation without publishing images or deploying Azure resources.
- Documentation and changelog describe each released feature.

### Phase 3

- Built-in and team-owned templates are discoverable through the same CLI.
- Team templates use the versioned manifest and renderer contract.
- Template directories can be configured persistently, via environment
  variables, or explicitly for one command.
- `azeng golden-path init-template` creates required starter files and an
  authoring guide without overwriting existing files.
- `azeng golden-path validate` validates a template manifest and its rendered
  output without creating a project directory.
- Invalid directories, malformed manifests, and duplicate template names fail
  with actionable errors.
- Tests validate discovery, generation, configuration, and failure cases.

Later phases require phase-specific acceptance criteria, tests and documentation
before implementation.

## 11. Out of scope

The CI scaffold does not publish containers or deploy Azure resources.
Pipeline analysis, governance assessments, cloud diagnostics and LLM-provider
integrations are outside the current Golden Path scope.

## 12. Risks, assumptions and future considerations

- Azure APIs and SDK behavior may require provider abstractions and rate-limit handling.
- IaC support must remain independent from the CLI core.
- Template schemas need versioning and compatibility policies.
- AI output can be nondeterministic and must remain advisory.
- Community governance must balance contribution flexibility with quality controls.
- Future web and Backstage integrations should call the same core services as the CLI.
