<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# EU Agent Governance for Azure

**Governance-as-code for AI agents on Microsoft Azure, mapped to the EU AI Act, GDPR and, for financial services, DORA.**

> **Status: under construction (pre-release).** Nothing here is ready to use yet. Content is being added phase by phase; see [Roadmap](#roadmap). Infrastructure code will be statically validated but has **not** been deployed by the author unless a release note says otherwise.

## What this is

Many organisations can already deploy an AI agent on Azure. Fewer can show an auditor *which* agents exist, *who* owns them, *what* risk class they are under the EU AI Act, and *where the evidence is* that each control works.

This repository is a reusable governance layer for that problem:

- a **risk-classification guide** for agents, including the provider-versus-deployer question;
- a **reference architecture** with seven control layers, and [**twelve architecture views**](docs/06-architecture-views.md): high-level design, application, infrastructure, network traffic, data flow, identity and access, security, change control, governance and evidence, resilience and exit, environments, and incident response;
- a **control matrix** that separates the legal basis of each control from good practice;
- **Azure Policy** definitions, and **Bicep and Terraform** built on Microsoft's Azure Verified Modules;
- an **agent manifest** schema and a small Python tool (`agentgov`) that checks manifests in CI and produces an evidence report.

It has a **generic core** for any EU organisation and a **financial-services profile** (DORA, BaFin, EBA, Consumer Credit Directive) as the first sector extension.

## Who it is for

- **Architects and platform teams** adopting agentic AI on Azure.
- **Risk, compliance and audit teams** who need controls traced to the regulation and to evidence.
- **Engineers** who want policy, IaC and a CI check they can reuse.

## Roadmap

| Phase | Content | Status |
| --- | --- | --- |
| 1 | Repository foundations | Done |
| 2 | [Scenario](docs/01-scenario.md) and [risk classification](docs/02-risk-classification.md) | Done |
| 3 | [Architecture](docs/03-architecture.md), [threat model](docs/04-threat-model.md), [decision records](docs/adr/README.md) | Done |
| 4 | [Control matrix](docs/05-control-matrix.md) and [financial-services profile](profiles/financial-services/README.md) | Done |
| 5 | [Azure Policy, Bicep and Terraform](infra/README.md) | Done |
| 5a | [Architecture views](docs/06-architecture-views.md) | Done |
| 6 | [Agent manifests, `agentgov` tool, CI](agents/README.md) | In review |
| 7 | Release v0.1.0 | Planned |

## Important notices

- **Not legal advice.** This repository explains how controls *can* map to regulation. It does not tell you whether your organisation complies. Consult qualified counsel.
- **Fictional example.** The example organisation, "Musterfirma Gruppe", and its subsidiary "Musterbank AG" are fictional.
- **Independent.** Not affiliated with or endorsed by Microsoft or any regulator. Product names belong to their owners.
- **Point in time.** Regulatory content carries an as-of date. Regulation and Azure services change; check the date before relying on anything.

## Licence

- Code, infrastructure, policy definitions, schemas and data files: [Apache License 2.0](LICENSE).
- Documentation: [Creative Commons Attribution 4.0 International](LICENSE-docs).

Each file states its licence in an SPDX header. See [NOTICE](NOTICE).

## Contributing

Contributions are welcome once v0.1.0 is released. See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and [SECURITY.md](SECURITY.md).
