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

Initial delivery: `python-api` scaffold with a FastAPI health endpoint, test,
Dockerfile and project documentation. Remaining deliverables include more workload
types, customizable templates, Kubernetes/IaC starters and CI/CD starter generation.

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
