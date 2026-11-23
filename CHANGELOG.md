<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Changelog

All notable changes are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Each release also states a **regulatory as-of date**: the date on which its regulatory references were last checked.

## [Unreleased]

### Added

- Repository foundations: licences, notices, contribution and security policies, issue templates and documentation CI.
- Reference scenario (fictional Musterfirma Gruppe, three agents) and a seven-step AI Act risk-classification guide with worked examples. Regulatory as-of date: 2026-11-23.
- Seven-layer reference architecture for Foundry prompt agents, OWASP agentic threat model, and architecture decision records 0001–0004 (model-access path, per-agent identity, provider/deployer role, region and data zone). Service as-of date: 2026-11-23.
- Machine-readable control matrix (19 core controls, 3 financial-services controls) separating legal basis from good practice, organisation file recording per entity whether DORA and the NIS2 measures apply, validator and renderer (`tools/render_controls.py`) with a CI check. Regulatory as-of date: 2026-11-23.
- Agent manifests for Agents A, B and C (schema, instructions, control status) and the `agentgov` Python tool: `check` validates manifests against the platform configuration and the control matrix, `report` builds an evidence pack per agent, `render` and `deploy` produce or create the Foundry agent definition. Tests and a CI workflow that uploads the evidence packs. Conditional controls carry a machine-readable `flag`.
- Three more architecture views: resilience and exit, environments and promotion, and incident response with reporting deadlines (GDPR, DORA, AI Act, NIS2). New financial-services control C-FS-04 (continuity, backup and exit; DORA Arts. 11, 12, 28(8)): 23 controls in total.
- Architecture views: nine Mermaid diagrams (high-level design, application, infrastructure, network traffic flow, data flow, identity and access, security, change control, governance and evidence), each marking what is built and what is planned.
- Governed agent platform as code in Bicep and Terraform, from one shared configuration file per entity: platform policy initiative and one custom policy, private networking, Foundry standard agent setup from Azure Verified Modules, one project per high-risk agent with runtime tool controls, data-plane tool and model policies, and logs. Configuration checker and CI that builds and validates both (nothing deployed). ADR-0005. Service as-of date: 2026-11-23.
- Quick start and reading guide in the README, an adoption guide (`docs/07-adoption-guide.md`) and a comparison with Microsoft's agent governance offerings (`docs/08-comparison.md`). As-of date: 2026-11-24.

### Changed

- AI Act Arts. 6(3)–(4) and 49(2) now bind only an Annex III use classified as not high-risk under the Art. 6(3) exception (`binds: annex-iii-exception`); a manifest records the Annex III point in that case.
- Architecture notes on Agent 365, Defender and the agent-kind policy updated to Microsoft's current documentation.
