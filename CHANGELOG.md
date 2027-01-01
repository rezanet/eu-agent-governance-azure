<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Changelog

All notable changes are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Each release also states a **regulatory as-of date**: the date on which its regulatory references were last checked.

## [Unreleased]

### Added

- High-level design (`docs/00-hld.md`) in a generic architecture-board format: decision requested, requirements, assumptions, design decisions, pilot conditions, risks and open decisions. As-of date: 2026-11-26.
- Onboarding guide (`docs/09-onboarding-an-agent.md`): how a fourth agent joins, who does what, and what `agentgov check` reports. The steps in `agents/README.md` now put classification first.
- A one-sentence key idea at the top of each document and key source file, and a section in `agents/README.md` on what `agentgov check` cannot catch.

## [0.1.0] – 2026-11-24

First release. Regulatory as-of date: **2026-11-23** (AI Act as amended by Regulation (EU) 2026/1744, GDPR, DORA, NIS2, Consumer Credit Directive). Service as-of date: **2026-11-24**. Nothing has been deployed by the author; the infrastructure code is built and validated in CI only.

### Added

- **Foundations:** licences (Apache-2.0 for code and data, CC BY 4.0 for documentation), notices, contribution and security policies, issue templates and CI.
- **Scenario and classification:** a fictional group (Musterfirma Gruppe, with Musterbank AG) running three agents, and a seven-step AI Act risk-classification guide with worked examples.
- **Architecture:** a seven-layer reference architecture for Foundry prompt agents, an OWASP agentic threat model, architecture decision records 0001–0005, and twelve architecture views in Mermaid, each marking what is built and what is planned.
- **Control matrix:** 23 controls (19 core, 4 financial-services) that separate legal basis from good practice. Each legal basis records when it binds: for which AI Act role, entity type and risk class, and from which date. An organisation file records per entity whether DORA and the NIS2 measures apply. Validator and renderer (`tools/render_controls.py`).
- **Platform as code:** Bicep and Terraform from one configuration file per entity: a platform policy initiative and one custom policy, private networking, the Foundry standard agent setup from Azure Verified Modules, one project per high-risk agent with runtime tool controls, data-plane tool and model policies, and logs. Configuration checker (`tools/check_infra_config.py`).
- **Agents and `agentgov`:** manifests for the three example agents and a Python tool that checks them against the platform and the control matrix (`check`), writes an evidence pack per agent (`report`), and produces or creates the Foundry agent definition (`render`, `deploy`).
- **Adoption:** a quick start that needs no Azure, an adoption guide and a comparison with Microsoft's agent governance offerings.

### Known limits

- Many controls in the example evidence packs are `partial` or `planned`; the [adoption guide](docs/07-adoption-guide.md#6-close-the-gaps) lists the main gaps, including the tool gateway, guardrail configuration, thread-store retention and erasure, and tracing.
- Several Foundry features used here are in preview: the approved-tools policy, project tool controls and agent guardrails.
- The AI Act obligations for Annex III high-risk systems apply from 2 December 2027; the evidence packs mark those articles with that date.

[Unreleased]: https://github.com/rezanet/eu-agent-governance-azure/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/rezanet/eu-agent-governance-azure/releases/tag/v0.1.0
