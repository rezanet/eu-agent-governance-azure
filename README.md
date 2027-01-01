<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# EU Agent Governance for Azure

> ## *You can build an AI agent in an afternoon.*
>
> ## *But can you prove it is under control?*

**Governance-as-code for AI agents on Microsoft Azure, mapped to the EU AI Act, GDPR and, for financial services, DORA.**

> **Status: v0.1.0, the first release.** All planned content is in place and checked in CI. The infrastructure code is statically validated but has **not** been deployed by the author. Treat a first deployment as a test in a sandbox subscription.

## What this is

Many organisations can already deploy an AI agent on Azure. Fewer can show an auditor *which* agents exist, *who* owns them, *what* risk class they are under the EU AI Act, and *where the evidence is* that each control works.

This repository is a reusable governance layer for that problem:

- a **risk-classification guide** for agents, including the provider-versus-deployer question;
- a **reference architecture** with seven control layers, and [**twelve architecture views**](docs/06-architecture-views.md): high-level design, application, infrastructure, network traffic, data flow, identity and access, security, change control, governance and evidence, resilience and exit, environments, and incident response;
- a **control matrix** that separates the legal basis of each control from good practice;
- **Azure Policy** definitions, and **Bicep and Terraform** built on Microsoft's Azure Verified Modules;
- an **agent manifest** schema and a small Python tool (`agentgov`) that checks manifests in CI and produces an evidence report.

It has a **generic core** for any EU organisation and a **financial-services profile** (DORA, BaFin, EBA, Consumer Credit Directive) as the first sector extension.

## Quick start

You need Python 3.11 or later and Git. Nothing below touches Azure or costs money.

```bash
git clone https://github.com/rezanet/eu-agent-governance-azure.git
cd eu-agent-governance-azure
pip install -e ".[test]"

agentgov check                  # check the three example agents against the control matrix
agentgov report --out reports   # write one evidence pack per agent to reports/
python tools/check_infra_config.py   # check the platform configuration files
pytest -q                       # run the tests
```

Then open `reports/agent-c-credit.md`: it lists the 23 controls that apply to a high-risk credit agent at a bank, the articles that bind each one, and what is implemented, partial or planned.

## Where to read next

| If you want to… | Read |
| --- | --- |
| Get the design on one page, or present it to an architecture board | [High-level design](docs/00-hld.md) |
| Understand the example | [Scenario](docs/01-scenario.md) |
| Classify an agent under the AI Act | [Risk classification guide](docs/02-risk-classification.md) |
| See the design | [Architecture](docs/03-architecture.md), [architecture views](docs/06-architecture-views.md), [decision records](docs/adr/README.md) |
| See the threats and controls | [Threat model](docs/04-threat-model.md), [control matrix](docs/05-control-matrix.md) |
| Deploy the platform | [Infrastructure](infra/README.md) |
| Govern your own agents | [Agents and `agentgov`](agents/README.md), [adoption guide](docs/07-adoption-guide.md) |
| Add one more agent | [Onboarding a new agent](docs/09-onboarding-an-agent.md) |
| Know how this fits with Microsoft's tools | [Comparison](docs/08-comparison.md) |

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
| 6 | [Agent manifests, `agentgov` tool, CI](agents/README.md) | Done |
| 7 | [Adoption guide](docs/07-adoption-guide.md), [comparison](docs/08-comparison.md), release v0.1.0 | Done |

## Important notices

- **Not legal advice.** This repository explains how controls *can* map to regulation. It does not tell you whether your organisation complies. Consult qualified counsel.
- **Fictional example.** The example organisation, "Musterfirma Gruppe", and its subsidiary "Musterbank AG" are fictional.
- **Independent.** Not affiliated with or endorsed by Microsoft or any regulator. Product names belong to their owners.
- **Point in time.** Regulatory content carries an as-of date. Regulation and Azure services change; check the date before relying on anything.

## Licence

- Code, infrastructure, policy definitions, schemas and data files: [Apache License 2.0](LICENSE).
- Documentation: [Creative Commons Attribution 4.0 International](LICENSE-docs).

Files state their licence in an SPDX header where the format allows one; JSON configuration files and agent instruction files follow the rule above by type (code and data, Apache-2.0). See [NOTICE](NOTICE).

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and [SECURITY.md](SECURITY.md).
