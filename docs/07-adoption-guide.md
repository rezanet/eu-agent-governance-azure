<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Adoption guide

> **Trust comes from proof, not from slides.**
>
> **As-of date: 2026-11-24.** Not legal advice. Nothing in this repository has been deployed by its authors.

This guide takes you from a copy of this repository to your own governed agents. It follows the order in which the decisions depend on each other: first the facts about your organisation, then each agent's classification, then the platform, then the agents, and finally the evidence.

```mermaid
flowchart LR
    O["1 · Organisation<br>entities, DORA, NIS2"] --> C["2 · Classify<br>each agent"]
    C --> M["3 · Manifests<br>one per agent"]
    O --> P["4 · Platform<br>config, policy, IaC"]
    P --> M
    M --> D["5 · Agent pipeline<br>check, deploy, pin"]
    D --> E["6 · Evidence<br>close the gaps"]
    E -.->|"purpose, tools,<br>data or users change"| C
```

## Before you start

- **Read** the [scenario](01-scenario.md), the [risk classification guide](02-risk-classification.md) and the [architecture](03-architecture.md). The rest of the repository assumes them.
- **Involve counsel and your data protection officer early.** This repository makes the legal reasoning visible and checkable. It does not make it correct for your organisation.
- **Install the tools** (Python 3.11 or later):

  ```bash
  pip install -e ".[test]"
  agentgov check
  ```

## 1. Describe your organisation

Replace [`governance/organisation.yaml`](../governance/organisation.yaml) with your legal entities. For each one, record:

| Field | Question | Effect |
| --- | --- | --- |
| `financial_entity` | Is the entity a financial entity under DORA Art. 2? | Decides whether DORA bases apply |
| `nis2_measures_apply` | Do the NIS2 risk-management measures and reporting duties apply? A financial entity under DORA usually answers no, because DORA is the sector-specific act | Decides whether NIS2 bases apply |
| `profiles` | Which control profiles apply? `core` always does; add `financial-services` for financial entities | Adds the profile's controls |

Classify per **legal entity**, not per group: the AI Act role, DORA and NIS2 all attach to the entity that runs the agent.

## 2. Classify each agent

Work through the [seven steps](02-risk-classification.md#the-seven-steps-at-a-glance) for every agent, including those you expect to be low-risk. Record for each one:

- the **risk class** (high-risk or not) and, for high-risk agents, the **Annex III point**;
- whether an **Art. 6(3) exception** is claimed. Record the Annex III point anyway: `agentgov` then adds the duty to document the assessment and register the system;
- the organisation's **AI Act role**: provider, deployer or both. Building an agent on a general-purpose model for your own use usually makes you both ([ADR-0003](adr/0003-provider-deployer-role.md));
- the answers to the **classification flags**, such as whether the agent processes personal data or a fundamental-rights impact assessment is required.

Write the reasoning down where the manifest's `classification.basis` can point to it. The examples point to the classification guide; your own agents should point to your own assessment.

## 3. Write a manifest per agent

Copy an example folder from [`agents/`](../agents/README.md) and adapt it. The closest starting points:

| Your agent | Start from |
| --- | --- |
| Not high-risk; drafts or suggests, a person acts | [agent-a-triage](../agents/agent-a-triage/manifest.yaml) |
| High-risk; employment, education or similar; writes back to a business system | [agent-b-cv](../agents/agent-b-cv/manifest.yaml) |
| High-risk at a financial entity; read-only | [agent-c-credit](../agents/agent-c-credit/manifest.yaml) |

`agentgov check` tells you which controls apply and fails until each one has a status (`implemented`, `partial` or `planned`) and a line of evidence or gap. Be honest: the evidence pack is only useful if `planned` means planned.

## 4. Configure and deploy the platform

1. **Write the platform configuration** for each entity, from [`infra/config/`](../infra/config/): region, network, model deployments, one project per high-risk agent, and the two tool allow-lists. Run `python tools/check_infra_config.py`.
2. **Choose Bicep or Terraform** for each environment, not both ([ADR-0005](adr/0005-infrastructure-as-code.md)).
3. **Deploy to a sandbox subscription first.** Deploying creates billable resources; read the [cost note](../infra/README.md#cost). Start platform policy in `Audit` mode if the subscription already holds resources.
4. **Finish the hub side**: peering, firewall rules for the identity endpoints without TLS inspection, and DNS. Then check the tool controls as described in [after deployment](../infra/README.md#after-deployment-before-creating-agents).
5. **Promote** through the environments in [view 11](06-architecture-views.md#11-environments-and-promotion), and switch platform policy to `Deny` in production.

## 5. Set up the agent pipeline

This repository's CI checks manifests, but it does not deploy agents, because it has no Azure credentials. Your pipeline should:

1. run `agentgov check --strict` on every pull request, once your controls are complete enough for `--strict` to pass;
2. deploy only from the main branch, with a workload identity that has **Foundry User** on the project and nothing more;
3. run `agentgov deploy` to create a new agent version;
4. for high-risk agents, **pin the endpoint** to the approved version before users get access, and move the pin only after approval. Foundry serves the latest version by default;
5. keep `agentgov report` output as a build artifact: it is the evidence pack for that version.

Remove every other identity that can write agents in production, and review that access regularly ([view 8](06-architecture-views.md#8-change-control)).

## 6. Close the gaps

The evidence packs list every control that is `partial` or `planned`. For the examples, these are the main gaps an adopter must close before high-risk use:

| Gap | Control | Where to start |
| --- | --- | --- |
| A gateway in front of MCP servers that authorises each agent identity, logs calls and inspects responses. Foundry guardrails do not yet scan MCP tool responses | C-TOOL-01, C-NET-01 | [Layer 5](03-architecture.md#layer-5-tools-and-egress) |
| Guardrail configuration beyond the default content filter, including indirect-attack detection where the tool supports it | C-MOD-01 | [Foundry guardrails](https://learn.microsoft.com/azure/foundry/guardrails/guardrails-overview) |
| Retention and erasure on the thread store (Cosmos DB), so that conversations are deleted on time and on request | C-DP-01 | [Data flow](06-architecture-views.md#5-data-flow) |
| Tracing of agent runs and an approval record in the client application | C-LOG-01, C-HO-01 | [Layer 7](03-architecture.md#layer-7-evidence) |
| Data protection and fundamental-rights impact assessments, privacy notices, information for workers and affected people | C-DP-01, C-FRA-01, C-DEP-01 | [Control matrix](05-control-matrix.md) |
| Provider duties for high-risk agents: quality management, technical documentation, conformity assessment, registration | C-PRV-01 | [Control matrix](05-control-matrix.md#c-prv-01) |
| For credit agents: extraction or redaction of payslips and bank statements before the agent sees them, so that special-category data is not used | C-FS-03 | [Data flow](06-architecture-views.md#5-data-flow) |
| Robustness and tool-misuse tests per release | C-TST-01 | [Threat model](04-threat-model.md) |
| Incident process with the reporting deadlines | C-INC-01 | [View 12](06-architecture-views.md#12-incident-response) |
| For financial entities: register of information, continuity and exit plans | C-FS-01, C-FS-04 | [Financial-services profile](../profiles/financial-services/README.md) |

## Keep it current

- **Reclassify** when an agent's purpose, tools, data or users change; `agentgov check` warns when a classification is more than a year old.
- **Recheck preview features** before each release: the approved-tools policy, project tool controls and agent guardrails are in preview.
- **Watch the dates.** Each document carries an as-of date. The AI Act's high-risk obligations for Annex III systems apply from 2 December 2027; changes to the AI Act before then are possible.
- **Report what you find.** Deployment reports, control gaps and regulatory changes are welcome as [issues](../CONTRIBUTING.md).
