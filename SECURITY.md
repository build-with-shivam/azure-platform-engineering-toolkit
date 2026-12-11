# Security Policy

## Reporting a vulnerability

Do not open a public issue for suspected vulnerabilities. Report security concerns
privately to the repository maintainers through the security contact listed in the
GitHub repository's Security or Advisory settings.

Please include a description, affected versions or commits, reproduction steps,
potential impact and suggested remediation if available. A maintainer will
acknowledge the report, assess severity and coordinate a fix and disclosure.

## Security principles

- Phase 1 performs local checks only and makes no Azure API calls.
- Future Azure operations default to read-only behavior.
- Credentials come from supported Azure credential chains; source code contains no
  real identities or subscription identifiers.
- Effective configuration output redacts secret-like values.
- Destructive operations require explicit confirmation and human approval.
