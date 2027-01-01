<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# How this compares with Microsoft's own tools

> **Microsoft's products enforce, detect and record. This repository works out what applies to each agent, and keeps the proof.**
>
> **As-of date: 2026-11-24.** Microsoft's agent governance offerings change often, and several features named here are in preview. Check the linked pages before relying on them.

This repository does not replace any Microsoft product. It sits between Microsoft's general guidance and its products: it decides, per agent and per legal entity, **which** EU obligations apply, **which** Azure settings meet them, and **where the evidence is**. The products below then enforce, detect or record.

## At a glance

| Offering | What it is | What it does for agent governance | Licence | How this repository relates |
| --- | --- | --- | --- | --- |
| [Cloud Adoption Framework: AI agents](https://learn.microsoft.com/azure/cloud-adoption-framework/ai-agents/architecture-governance) | Guidance | Risk-based governance, accountable owner and risk classification per agent, central inventory, least privilege | Free | Turns that guidance into files and checks, and adds the EU legal mapping that the framework leaves to each organisation |
| [Foundry governance](https://learn.microsoft.com/azure/foundry/control-plane/overview) | Built into the platform | Model and tool policies, project tool controls, guardrails, a compliance view of policy results | Part of Azure; resources are billed | Configures these controls from one file per entity ([infra](../infra/README.md)), and checks that agents fit them before they are saved |
| [Microsoft Entra Agent ID](https://learn.microsoft.com/entra/agent-id/what-is-microsoft-entra-agent-id) | Identity platform | One identity per agent, with owners, sponsors, Conditional Access and lifecycle | Governance features need Entra Agent ID licences | Relies on it: Foundry creates the identity; the manifest names the owner and sponsor ([ADR-0002](adr/0002-per-agent-identity.md)) |
| [Microsoft Agent 365](https://learn.microsoft.com/microsoft-agent-365/overview) | Control plane in Microsoft 365 | Tenant-wide agent registry, lifecycle actions, Defender and Purview integration | Per user; viewing the registry needs only an admin role | Complements it: the manifest is the design-time record, Agent 365 the run-time inventory. Reconciling the two finds unregistered agents |
| [Purview Compliance Manager](https://learn.microsoft.com/purview/compliance-manager-assessments#assessments-for-ai-regulations) | Compliance assessment | Premium templates for the EU AI Act, ISO/IEC 42001, ISO/IEC 23894 and the NIST AI RMF, with improvement actions | Premium templates are licensed | Different level: Compliance Manager assesses the tenant against a regulation; this repository decides per agent which articles bind and records the status in Git |
| [Azure Policy regulatory compliance initiatives](https://learn.microsoft.com/azure/governance/policy/samples/built-in-initiatives#regulatory-compliance) | Built-in policy initiatives | *EU AI Act 2024 1689* (6 policies), *DORA 2022 2554* (134) and *EU 2022/2555 (NIS2) 2022* (179) map Azure resource settings to articles and report compliance | Part of Azure Policy; Regulatory Compliance is in preview | Complementary: they audit how Azure resources are configured, across the subscription. This repository decides which articles bind each agent and assigns its own platform initiative. Assign the built-in ones too if you want their dashboard |
| [Microsoft Defender for AI agents](https://learn.microsoft.com/defender-xdr/security-for-ai/defender-security-for-ai) | Security operations | Agent discovery, posture recommendations, threat detection | For Foundry agents, needs Agent 365 since 1 July 2026 | Not configured here; listed as an integration in the [architecture](03-architecture.md#supporting-services) |
| [Azure Verified Modules](https://github.com/Azure/terraform-azurerm-avm-ptn-aiml-ai-foundry) and the [AI landing zone](https://github.com/Azure/terraform-azurerm-avm-ptn-aiml-landing-zone) | Infrastructure as code | A Foundry account with private networking and the standard agent setup; the landing zone adds the wider platform | Open source | Uses the Foundry pattern module and adds policy, tool controls and logging around it ([ADR-0005](adr/0005-infrastructure-as-code.md)) |

## What this repository adds

- **Legal basis separated from good practice.** Every control says which article binds, for which AI Act role, entity type and risk class, and what is only good practice ([control matrix](05-control-matrix.md)). A control that does not bind is not dressed up as a legal duty.
- **Per-agent applicability.** The same matrix gives a low-risk triage agent 13 controls and a high-risk credit agent 23. The difference follows from the classification, not from preference.
- **Checks before anything reaches Azure.** `agentgov check` fails a pull request when a manifest's tools, model, project, risk class or approval rules do not fit the platform or the classification. Azure Policy then checks again at save time, and project tool controls at run time.
- **Evidence in the repository.** Each agent's evidence pack lists its controls, the articles that bind, and the status and evidence of each, tied to a commit.
- **Sector profile.** DORA, the Consumer Credit Directive and supervisory expectations for financial entities as an add-on, not mixed into the core.

## What it does not do

- It does not enforce anything at run time by itself; Azure Policy, Foundry and the gateway do.
- It does not discover agents created outside the pipeline; Entra Agent ID and Agent 365 do.
- It does not detect attacks; Defender and the Foundry guardrails do.
- It does not assess the whole tenant against a regulation; Compliance Manager does.
- It does not give legal advice. It makes legal reasoning visible so that counsel can check it.

## Using them together

A typical combination for a regulated organisation:

1. **Design time:** manifests, classification and the control matrix from this repository, reviewed in pull requests.
2. **Deploy time:** the infrastructure code with Azure Policy and project tool controls; the agent pipeline creates and pins agent versions.
3. **Run time:** Foundry guardrails and a gateway on tool traffic; Entra Agent ID for access; Defender for detection, where licensed.
4. **Oversight and audit:** evidence packs per agent version; Agent 365 or the Entra agent list reconciled against the manifests; Compliance Manager for the tenant-wide view, where licensed.

## Sources

Checked 2026-11-24:

- [Architecture and governance for AI agents](https://learn.microsoft.com/azure/cloud-adoption-framework/ai-agents/architecture-governance) (Cloud Adoption Framework)
- [Foundry governance](https://learn.microsoft.com/azure/foundry/control-plane/overview) and [monitor compliance in Foundry](https://learn.microsoft.com/azure/foundry/control-plane/how-to-manage-compliance-security)
- [What is Microsoft Entra Agent ID?](https://learn.microsoft.com/entra/agent-id/what-is-microsoft-entra-agent-id) and [Agent Registry convergence with Agent 365](https://learn.microsoft.com/entra/agent-id/agent-registry-convergence)
- [Agent 365 overview](https://learn.microsoft.com/microsoft-agent-365/overview), [service description](https://learn.microsoft.com/office365/servicedescriptions/microsoft-agent-365/microsoft-agent-365) and [integration with Foundry](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-365-integration)
- [Assessments for AI regulations in Compliance Manager](https://learn.microsoft.com/purview/compliance-manager-assessments#assessments-for-ai-regulations) and [regulation licensing](https://learn.microsoft.com/purview/compliance-manager-regulations#regulation-availability-and-licensing)
- [Transition of agent security capabilities to Agent 365](https://learn.microsoft.com/defender-xdr/security-for-ai/transition-agent-security-to-agent-365)
- [Azure Policy built-in initiatives: regulatory compliance](https://learn.microsoft.com/azure/governance/policy/samples/built-in-initiatives#regulatory-compliance)
- [Foundry guardrails: intervention points and supported tools](https://learn.microsoft.com/azure/foundry/guardrails/intervention-points#supported-tools)
