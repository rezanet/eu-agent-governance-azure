<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Sources and provenance

This log records where the content of each artefact comes from. Everything in this repository is built from **public sources** and a **fictional scenario**. No confidential or internal material of any organisation is used.

| Artefact | Public sources used | Checked on |
| --- | --- | --- |
| `LICENSE` | Apache License 2.0, canonical text | 2026-11-23 |
| `LICENSE-docs` | Creative Commons Attribution 4.0 International | 2026-11-23 |
| `docs/01-scenario.md` | Fictional scenario; AI Act Art. 3(3)–(4), Annex III | 2026-11-23 |
| `docs/02-risk-classification.md` | AI Act (Reg. 2024/1689) as amended by Reg. 2026/1744; GDPR; Directive 2023/2225; CJEU C-634/21; BetrVG §§ 87, 90, 95; AGG. Secondary commentary used only to locate Omnibus changes (White & Case, Cuatrecasas, Lewis Silkin, Cooley) | 2026-11-23 |
| `docs/03-architecture.md`, `docs/adr/*` | Microsoft Learn: Foundry agent identity, Agent 365 integration, guardrails and intervention points, Prompt Shields, bring-your-own-model, API Management AI gateway, toolbox tool approval, Foundry networking, deployment types; AI Act | 2026-11-23 |
| `docs/04-threat-model.md` | OWASP Top 10 for Agentic Applications 2026 (OWASP GenAI Security Project) | 2026-11-23 |
| `governance/controls.yaml`, `profiles/financial-services/*`, `docs/05-control-matrix.md` | AI Act (as amended); GDPR; NIS2 (Dir. 2022/2555) Arts. 2-4, 21, 23; DORA (Reg. 2022/2554) Arts. 6, 8, 9, 17-19, 28(3); Directive 2023/2225 Art. 18; EBA/GL/2020/06 s. 4.3.4; BaFin Orientierungshilfe zu IKT-Risiken beim Einsatz von KI (18 Dec 2025); OWASP Top 10 for Agentic Applications 2026 | 2026-11-23 |
| `infra/*`, `tools/check_infra_config.py`, `docs/adr/0005-*` | Microsoft Learn: Foundry Agent Service regions and networking, model region availability, deployment types, govern tools, model-deployment policies, Foundry RBAC, private endpoint DNS zones; built-in policy definitions from Azure/azure-policy; Azure Verified Modules (Bicep `avm/ptn/ai-ml/ai-foundry` 0.7.1, MIT; Terraform `avm-ptn-aiml-ai-foundry` 0.14.0, MIT). `governed-project.bicep` adapts MIT-licensed AVM code, attributed in the file | 2026-11-23 |
| `docs/06-architecture-views.md` | Summarises the sources of docs/03, docs/04, docs/05 and infra/README.md; network paths checked against Microsoft Learn (Foundry networking deep dive, outbound network isolation, private networking limitations) | 2026-11-23 |
| `agents/*`, `agentgov/*` | Microsoft Learn: create a prompt agent, MCP tool (allowed_tools, require_approval), configure agent (version_selector), Azure AI Projects client library for Python 2.11; the control matrix and platform configuration of this repository | 2026-11-23 |

Rows are added as each artefact is created.
