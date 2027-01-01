<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# High-level design: governed AI agent platform on Azure

> **The agent prepares, a person decides, and every step leaves evidence.**
>
> **As-of date: 2026-11-26.** Reference design for the fictional [Musterfirma Gruppe](01-scenario.md). Not legal advice. Nothing in this repository has been deployed by its authors.

This is the document an architecture working group (AWG) reads first. It states the decision requested, then summarises the design and links to the detailed documents rather than repeating them. Adopters can copy it as a template: replace the example organisation, keep the structure.

## Document control

| Item | Value |
| --- | --- |
| Document | High-level design (HLD), governed AI agent platform |
| Version | 0.1 (draft for AWG review) |
| Owner | Solution architect, platform team |
| Business sponsor | Chief Operating Officer, Musterfirma AG |
| Reviewers | Enterprise architecture, information security, data protection officer, risk and compliance, platform engineering |
| Status | Submitted for decision |
| Related | [Architecture](03-architecture.md), [architecture views](06-architecture-views.md), [decision records](adr/README.md), [threat model](04-threat-model.md), [control matrix](05-control-matrix.md) |

## 1. Decision requested

The AWG is asked to:

1. **Approve the governed agent platform** for Musterfirma AG as the standard way to run AI agents on Azure: one platform per legal entity, built from code, with the controls in [section 6](#6-architecture-overview).
2. **Approve a pilot of Agent A** (customer-enquiry triage, not high-risk) on that platform, subject to the [pilot conditions](#11-pilot-conditions). The pilot runs in the production subscription with production policy, on real customer enquiries, for one team and a fixed period. For GDPR it is production processing.
3. **Note that Agents B and C are not approved by this decision.** Both are high-risk under the AI Act. Each returns to the AWG once its open gaps are closed ([section 12](#12-path-to-high-risk-agents)).

The AWG is not asked to approve general roll-out of any agent, a standby region, or changes to the hub network.

## 2. Executive summary

The group wants three AI agents: one triages customer enquiries, one pre-screens job applicants, and one pre-screens consumer credit applications. In every case the agent prepares and a person decides. Two of the three are high-risk under the EU AI Act, and the bank's agent also falls under DORA and the Consumer Credit Directive.

The design runs the agents in **Microsoft Foundry Agent Service** in an EU region, inside the group's network, and governs them in **seven layers**: identity, registry and change control, platform policy, model access, tools and egress, human oversight, and evidence. Everything is code: the platform in Bicep or Terraform, the controls in a machine-readable matrix, and each agent in a manifest that CI checks before it can be deployed.

The platform and its controls are written as code and validated in CI, but not yet deployed. Several controls that matter for real use are still planned: the tool gateway, guardrail configuration, conversation retention and tracing. That is why the decision requested is a **pilot of the one agent that is not high-risk**, with conditions, rather than production.

## 3. Context and scope

**Business context.** Staff spend time reading enquiries, CVs and credit files before they can act. Agents can prepare that reading. The group operates in Germany, so the AI Act, GDPR and, for the bank, DORA apply. See the [scenario](01-scenario.md).

| In scope | Out of scope |
| --- | --- |
| Foundry prompt agents for Agents A, B and C | Building or fine-tuning models |
| Platform per legal entity: network, policy, Foundry, logs | Hub network, firewall and DNS (owned by the network team) |
| Agent manifests, control matrix, CI checks, evidence packs | The client applications and business systems the agents use |
| Tool access through MCP servers behind a gateway | Agents that act without a person deciding |
| Classification under the AI Act; mapping to GDPR, DORA, NIS2, Consumer Credit Directive | Legal sign-off, which stays with counsel and the DPO |

## 4. Requirements

### Functional

| ID | Requirement | Met by |
| --- | --- | --- |
| F-1 | Agent A classifies an enquiry and drafts a reply that a service agent edits and sends | Agent A manifest and instructions; CRM tool with approval |
| F-2 | Agent B summarises an application against the role profile; a recruiter decides | Agent B manifest; applicant-tracking tool with approval |
| F-3 | Agent C summarises a credit application with sources; a credit officer decides | Agent C manifest; read-only credit tools |
| F-4 | Every write to a business system is approved by a person first | `require_approval: always` on write tools, checked in CI |
| F-5 | Each agent version has an evidence pack: controls, binding articles, status | `agentgov report` |

### Non-functional

*Status: **in code** means written and validated in CI, not yet deployed.*

| ID | Area | Requirement | Met by | Status |
| --- | --- | --- | --- | --- |
| N-1 | Data residency | Data stored in Germany West Central; model processing within the EU Data Zone | Allowed-locations and deployment-type policies ([ADR-0004](adr/0004-region-and-data-zone.md)). Musterfirma's configuration also allows Sweden Central as a future standby | In code |
| N-2 | Network | No public access to the platform, except the Log Analytics endpoints (Entra ID only); agent traffic leaves through the hub firewall | Private endpoints, injected agent subnet, platform policy | In code; hub peering, firewall and DNS are the network team's |
| N-3 | Identity | One identity per agent, least privilege, no keys | Entra agent identities ([ADR-0002](adr/0002-per-agent-identity.md)); key access denied on Foundry | Partial: per-tool authorisation at the gateway is planned |
| N-4 | Tool control | An agent can call only approved tools, at save time and at run time | Approved-tools policy and project tool controls, kept aligned; per-agent authorisation at the gateway | Partial: policies in code (preview); gateway planned |
| N-5 | Auditability | Platform logs kept 365 days; decisions traceable to an agent version and an approver | Log Analytics; manifests in Git; evidence packs; approval records in the client application | Logs in code; tracing and approval records planned |
| N-6 | Change control | Only CI can change agents in production; every change reviewed | CI has Foundry User only; pull-request checks; other writers removed by access review | Partial: pipeline and drift check planned |
| N-7 | Availability and recovery | Recovery objectives set per agent by its business owner; recovery by redeployment from Git | [View 10](06-architecture-views.md#10-resilience-and-exit) | Objectives to be set; standby not built |
| N-8 | Cost | Fixed platform cost per entity known and approved before the pilot | [Section 10](#10-cost) | Estimate due before pilot start (P-1) |

## 5. Assumptions, constraints and dependencies

| Type | Item |
| --- | --- |
| Assumption | Each legal entity gets its own subscription and platform; agents of different entities never share one |
| Assumption | The group's hub network, firewall and private DNS exist and can be peered |
| Assumption | Business systems expose MCP servers, or will, behind the group's API Management |
| Constraint | Germany West Central, with EU Data Zone processing; the model must be offered there as Data Zone Standard |
| Constraint | Prompt agents only; no hosted agents. Not yet enforced by policy: the deny-agent-kinds policy is not available in Germany West Central |
| Constraint | Several Foundry features used are in preview: the approved-tools policy, project tool controls, agent guardrails |
| Dependency | Network team: peering, firewall rules for the identity endpoints without TLS inspection, DNS |
| Dependency | Integration team: API Management gateway and MCP servers for CRM, applicant tracking and credit systems |
| Dependency | DPO and counsel: DPIA, classification sign-off, Art. 50 and Art. 26 decisions |

## 6. Architecture overview

```mermaid
flowchart LR
    subgraph People["People"]
        U1["Customers<br>(enquiries)"]
        U2["Staff: service agents,<br>recruiters, credit officers"]
        U3["Risk, compliance<br>and audit"]
        U4["Platform team"]
    end

    CA["Client applications<br>show results beside sources,<br>record approvals"]

    subgraph Platform["Governed agent platform on Azure (EU region)"]
        CTRL["Platform controls<br>policy, private network,<br>tool allow-lists"]
        AGT["Agents A, B, C<br>Microsoft Foundry"]
        EVD["Logs<br>Log Analytics"]
        RPT["Evidence report"]
    end

    GW["Tool gateway<br>API Management"]

    subgraph Biz["Business systems"]
        CRM["CRM"]
        ATS["Applicant tracking"]
        CB["Credit files and bureau"]
    end

    GIT["Git repository<br>IaC, controls, manifests"]

    U1 --> CA
    U2 --> CA
    CA --> AGT
    AGT --> GW
    GW --> CRM
    GW --> ATS
    GW --> CB
    CTRL -.->|governs| AGT
    AGT -.-> EVD
    CA -.->|approvals| EVD
    EVD --> RPT --> U3
    U4 --> GIT
    GIT -->|deploys platform| CTRL
    GIT -.->|deploys agents| AGT

    classDef planned stroke-dasharray: 5 5
    class CA,AGT,GW,CRM,ATS,CB planned
```

Solid boxes are built by this repository; dashed boxes are planned or owned outside it. The other eleven views zoom in: [application, infrastructure, network, data, identity, security, change control, governance, resilience, environments and incidents](06-architecture-views.md).

### Building blocks

| Layer | What it does | Main services | Status |
| --- | --- | --- | --- |
| 1. Identity | One Entra identity per agent; least privilege; owner and sponsor | Entra Agent ID, Azure RBAC | Partial |
| 2. Registry and change control | Manifest per agent, checked in CI; only CI writes agents | Git, `agentgov`, Foundry versions | Partial: checks built; pipeline, access review and drift check to do |
| 3. Platform policy | Region, private access, deployment types, no keys, approved models and tools | Azure Policy | In code |
| 4. Model access | Pinned model deployments in the EU Data Zone; guardrails | Foundry models, guardrails | Partial |
| 5. Tools and egress | MCP tools through a gateway; all egress through the hub firewall | Tool controls, API Management, Azure Firewall | Partial |
| 6. Human oversight | A person approves every write and makes every decision | Tool approval, client applications | Partial |
| 7. Evidence | Logs, evidence pack per agent version | Log Analytics, `agentgov report` | Partial |

Details: [architecture](03-architecture.md) and [infrastructure](../infra/README.md).

### Alternatives considered

| Option | Why not chosen as the default |
| --- | --- |
| Keep the manual process | Staff time stays the bottleneck; it remains the fallback if the pilot stops |
| Low-code agents in Copilot Studio | Governed through Power Platform environments rather than Azure Policy and infrastructure as code; weaker fit with the per-entity network and policy model used here. Suitable for personal-productivity agents |
| Agents in custom application code, calling models directly | The organisation would build agent state, tool approval and identity itself; Foundry Agent Service provides them |
| Agent 365 as the governance layer | Complements this design rather than replacing it: run-time inventory and security, licensed per user ([comparison](08-comparison.md)) |

### Principles applied

- **A person decides.** Agents prepare; every consequential action needs a person.
- **Least privilege by default.** Deny unless allowed: tools, models, regions and network paths.
- **Everything as code, reviewed.** Platform, controls and agents change only through pull requests.
- **Separate legal duty from good practice.** Each control states whether law requires it, and for whom.
- **One platform per legal entity.** Obligations attach to entities, so platforms do too.

## 7. Key design decisions

| ADR | Decision | Main alternative rejected | Consequence |
| --- | --- | --- | --- |
| [0001](adr/0001-model-access-path.md) | Agents call models in their own Foundry project, under Foundry guardrails; the gateway fronts tools and non-agent apps | Routing agent model calls through the AI gateway | Native prompt-attack controls, and tool controls for supported tools (not MCP, so the gateway compensates); token limits only per deployment |
| [0002](adr/0002-per-agent-identity.md) | One Entra identity per agent; on-behalf-of the user where a tool supports it (preview) | One shared project identity | Per-agent least privilege and audit; more identities to review |
| [0003](adr/0003-provider-deployer-role.md) | Default AI Act role for an in-house agent: provider and deployer, per legal entity | Defaulting to deployer only, or deciding case by case | Provider duties apply to high-risk agents; the design supports them |
| [0004](adr/0004-region-and-data-zone.md) | Germany West Central (Sweden Central if availability changes), EU Data Zone Standard; regional Standard where in-country processing is required | Global Standard (weakest residency) | Processing within the EU Data Boundary with good model availability |
| [0005](adr/0005-infrastructure-as-code.md) | Foundry pattern module in Bicep and Terraform, from one config file per entity; CI gets Foundry User only | Hand-written resources; the Terraform-only AI landing-zone module | One source of truth; the agent pipeline cannot switch off tool controls |

## 8. Security, privacy and compliance

**Classification** ([guide](02-risk-classification.md)):

| Agent | Entity | AI Act | Other law | Controls that apply |
| --- | --- | --- | --- | --- |
| A: customer triage | Musterfirma AG | Not high-risk | GDPR | 13 |
| B: CV screening | Musterfirma AG | High-risk, Annex III 4(a) | GDPR | 18 |
| C: credit pre-screening | Musterbank AG | High-risk, Annex III 5(b) | GDPR, DORA, Consumer Credit Directive | 23 |

The AI Act obligations for Annex III high-risk systems apply from 2 December 2027; the evidence packs mark those articles with that date.

**Threats.** The [threat model](04-threat-model.md) follows the OWASP agentic threats. The main ones and their answers:

- **Indirect prompt injection** through tool responses, for example a customer email read by `get_ticket`: least-privilege tools, approval on writes, Prompt Shields with document-attack detection, and content safety at the gateway. Foundry guardrails do not yet scan MCP tool responses, so the gateway carries that part.
- **Excessive agency:** read-only where possible; every write approved by a person; allow-lists at save time and at run time.
- **Data leakage:** private network, EU-only processing, logs at metadata level for agents that are not high-risk.
- **Uncontrolled change:** manifests checked in CI; only CI should write agents, enforced by access review; agent versions pinned.

**Controls.** The [control matrix](05-control-matrix.md) has 23 controls and separates what the law requires from good practice. Each agent's evidence pack shows which apply, the binding articles, and their status.

## 9. Operations

| Topic | Approach | Detail |
| --- | --- | --- |
| Change and release | Pull request, `agentgov check`, deploy from main, pin high-risk versions | [View 8](06-architecture-views.md#8-change-control) |
| Environments | Sandbox, test, production per entity; policy `Audit` first, `Deny` in production | [View 11](06-architecture-views.md#11-environments-and-promotion) |
| Monitoring | Platform logs in Log Analytics; tracing of agent runs planned | [Layer 7](03-architecture.md#layer-7-evidence) |
| Resilience | Redeploy from Git; people are the fallback; standby region not built | [View 10](06-architecture-views.md#10-resilience-and-exit) |
| Incidents | Contain, assess, report within the GDPR, AI Act and DORA deadlines | [View 12](06-architecture-views.md#12-incident-response) |

## 10. Cost

No estimate is included: prices depend on region, agreements and usage. The fixed cost per entity is driven by:

- **Azure AI Search** at Standard tier with three replicas, part of the standard agent setup;
- **Cosmos DB** for conversation state;
- **private endpoints** and **Log Analytics** ingestion and retention (365 days);
- **model usage**, billed per token, which depends on volume.

Before the pilot (P-1), the platform team prices this in the [Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/) for Germany West Central, separately for the fixed platform and for the expected token volume of the pilot, and adds the figures to this section for approval. Optional services with their own licences, such as Agent 365, Defender for AI agents and Purview, are not part of this design ([comparison](08-comparison.md)).

## 11. Pilot conditions

Agent A may start the pilot when all of these are met; each closes a gap in its [control statuses](../agents/agent-a-triage/manifest.yaml) or is a deployment step. Target dates are set by the AWG relative to the pilot start (T).

| # | Condition | Control | Owner | Due |
| --- | --- | --- | --- | --- |
| P-1 | Platform deployed to the production subscription with policy in `Deny`; tool controls read back after deployment; hub peering, firewall rules for the identity endpoints and DNS complete; cost estimate approved | C-POL-01, C-NET-01, C-TOOL-01 | Platform and network teams | T − 4 weeks |
| P-2 | CRM MCP server behind the gateway, which authorises Agent A's identity, allows only `get_ticket` and `create_reply_draft`, logs each call and applies a content-safety policy to tool responses | C-TOOL-01, C-ID-01 | Integration team | T − 3 weeks |
| P-3 | Guardrails beyond the default: Prompt Shields for user prompt attacks and for document attacks | C-MOD-01 | Platform team | T − 3 weeks |
| P-4 | Data protection: lawful basis recorded (GDPR Art. 6), record of processing updated (Art. 30), DPIA screening done, privacy notice updated, conversation retention set with a manual erasure procedure, and payment-card numbers pasted into emails masked before the agent reads them | C-DP-01 | DPO, integration team | T − 2 weeks |
| P-5 | Processor terms with the cloud provider referenced from the contract register (GDPR Art. 28) | C-TP-01 | Procurement, DPO | T − 2 weeks |
| P-6 | AI Act Art. 50 decisions recorded: staff know they use an AI system; whether drafted replies need marking | C-TRA-01 | Counsel | T − 2 weeks |
| P-7 | Minimum tests passed: prompt injection through a ticket, and attempts to call tools outside the allow-list | C-TST-01 | Platform team, security | T − 1 week |
| P-8 | Service agents trained; incident runbook agreed with security operations, including who disables the agent | C-LIT-01, C-INC-01 | Customer service, security | T − 1 week |
| P-9 | Works council agreement on the pilot, since edit rates and timings measure staff performance (BetrVG § 87(1) no. 6) | | HR, business owner | T − 1 week |
| P-10 | Scope, success measures and stop criteria agreed (see below); approvals of drafts recorded in the CRM | C-HO-01 | Business owner | T |

**Scope and success.** One customer-service team, eight to twelve weeks. The business owner proposes thresholds for time saved per enquiry, the share of drafts sent with only minor edits, and complaint rates, and the AWG confirms them.

**Stop criteria and kill switch.** The business owner or security operations stops the pilot on any of: a confirmed prompt-injection incident, personal data sent to the wrong customer, a draft sent without review, or a guardrail or gateway control found disabled. To stop, remove the agent's access at the gateway, which takes effect at once, then delete or unpin the agent version. Foundry's own enable/disable switch for agents is not yet available.

## 12. Path to high-risk agents

Agents B and C come back to the AWG separately. Beyond the pilot conditions, each needs at least:

- the provider duties for high-risk systems: risk management, technical documentation, quality management, conformity assessment and registration (C-PRV-01);
- a fundamental-rights impact assessment where required (Agent C), and information for affected people (C-FRA-01, C-DEP-01);
- tracing of agent runs and approval records in the client application (C-LOG-01, C-HO-01);
- robustness and tool-misuse tests per release (C-TST-01);
- for Agent C: extraction or redaction of payslips and bank statements before the agent sees them (C-FS-03), and DORA continuity and exit plans (C-FS-04).

The [adoption guide](07-adoption-guide.md#6-close-the-gaps) lists the full set.

## 13. Ownership after the pilot

| Activity | Business owner | Platform team | Integration team | Security operations | DPO and counsel |
| --- | --- | --- | --- | --- | --- |
| Agent purpose, instructions, success measures | A/R | C | | | C |
| Platform, policy, deployments | I | A/R | C | C | |
| Tools, gateway, MCP servers | C | C | A/R | C | |
| Monitoring and incidents | I | R | R | A | C |
| Classification, DPIA, Art. 50 decisions | A | C | | | R |
| Residual-risk acceptance | A | C | C | C | C |

*A: accountable, R: responsible, C: consulted, I: informed.*

## 14. Risks, issues and open decisions

| ID | Type | Description | Impact | Mitigation | Owner |
| --- | --- | --- | --- | --- | --- |
| R-1 | Risk | Preview features (tool policy, tool controls, guardrails) change or are withdrawn | Controls stop working or need rework | Recheck before each release; read tool controls back after every deployment; the gateway remains an independent control | Platform team lead |
| R-2 | Risk | Prompt injection through MCP tool responses, which guardrails do not scan | Agent misled; data leaked or wrong draft | Gateway inspection; approval on writes; read-only tools | Security |
| R-3 | Risk | A project connection points elsewhere than the approved `server_url` | Agent calls an unapproved endpoint | Keep them identical; check connection targets after deployment | Platform team |
| R-4 | Risk | Staff rely on drafts without reading them (automation bias) | Wrong replies or decisions | Training; sources shown beside results; edit-rate monitoring | Business owner |
| R-5 | Risk | Region outage | Agent unavailable; conversations lost | People are the fallback; redeploy from Git; standby region later | Platform team |
| R-6 | Risk | A hosted agent is created although the design allows only prompt agents; no policy enforces this in the region yet | Unreviewed code runs in the platform | Access review of agent writers; add the deny-agent-kinds policy when available | Platform team |
| R-7 | Risk | Customers paste payment-card or health data into emails | Data the agent should not see is processed | Masking at the MCP server (P-4); instructions; DPIA | DPO, integration team |
| I-1 | Issue | Conversation retention and erasure on the thread store are not automated | GDPR retention and erasure duties | Manual procedure for the pilot (P-4); automate before production | Platform team, DPO |
| I-2 | Issue | Nothing has been deployed yet; the code is validated only | Unknown deployment defects | Deploy to a sandbox subscription before production (P-1) | Platform team |
| I-3 | Issue | Processor terms with the cloud provider not yet referenced from the contract register | No personal data may be processed | P-5 | Procurement, DPO |
| D-1 | Open decision | Recovery objectives for Agent A | Sizing of any standby | Business owner sets them before production | Business owner |
| D-2 | Open decision | Whether Agent A's drafted replies need marking under Art. 50(2) | Product change in the CRM | Counsel decides (P-6) | Counsel |
| D-3 | Open decision | Pilot success thresholds | Whether the pilot is judged a success | Business owner proposes; AWG confirms (P-10) | Business owner |
| D-4 | Open decision | Who signs residual-risk acceptance for Agent A | Approval cannot be completed without it | Business owner, as accountable for the agent | AWG |

## 15. References

- [Scenario](01-scenario.md), [risk classification](02-risk-classification.md), [architecture](03-architecture.md), [threat model](04-threat-model.md), [control matrix](05-control-matrix.md), [architecture views](06-architecture-views.md), [adoption guide](07-adoption-guide.md), [comparison](08-comparison.md)
- [Decision records](adr/README.md), [infrastructure](../infra/README.md), [agents and `agentgov`](../agents/README.md)
