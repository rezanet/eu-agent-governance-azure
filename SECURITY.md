<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Security policy

## Reporting a vulnerability

Please **do not** open a public issue for a security problem.

Report it privately through GitHub: on this repository, open the **Security** tab and choose **Report a vulnerability**. You will get an acknowledgement within seven days. This is a best-effort, single-maintainer project, so fixes may take longer.

## What is in scope

- Infrastructure or policy definitions that weaken security when used as documented (for example, a setting that exposes a resource publicly).
- The `agentgov` tool, its dependencies and the CI workflows in `.github/workflows`.
- Secrets or sensitive data committed by mistake.

## What is out of scope

- Vulnerabilities in Azure services or Microsoft modules themselves; report those to Microsoft.
- Deployments that changed the defaults.

## Supported versions

Only the latest release receives fixes.
