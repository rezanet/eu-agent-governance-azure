<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# 6. Architecture views

> **As-of date: 2026-11-23.** These diagrams show the reference design for the fictional [Musterfirma Gruppe](01-scenario.md). They match the [architecture](03-architecture.md), the [control matrix](05-control-matrix.md) and the [infrastructure code](../infra/README.md). Where a part is not built yet, the diagram says so.

Each view answers one question for one audience. Read the high-level view first; the others zoom in.

| View | Question it answers | Main audience |
| --- | --- | --- |
| [1. High-level design](#1-high-level-design) | What is the solution, and who uses it? | Everyone |
| [2. Application](#2-application) | Which components make up an agent, and how do they work together? | Architects, developers |
| [3. Infrastructure](#3-infrastructure) | Which Azure resources are deployed, and where? | Platform engineers |
| [4. Network traffic flow](#4-network-traffic-flow) | Which path does each kind of traffic take? | Network and security engineers |
| [5. Data flow](#5-data-flow) | Where does personal data go, where is it kept, and for how long? | Data protection officers |
| [6. Identity and access](#6-identity-and-access) | Who and what can do what, at which scope? | Identity and security teams |
| [7. Security](#7-security) | Where are the trust boundaries, and which control protects each? | Security architects, auditors |
| [8. Change control](#8-change-control) | How does an agent get from Git to production, and how is drift found? | Platform and DevOps teams |
| [9. Governance and evidence](#9-governance-and-evidence) | How does a legal duty become a control, and what proves it? | Risk, compliance and audit |

In the diagrams, **dashed boxes are planned** (Phase 6 or later) or **outside this repository** (for example the hub network, which a central team owns).

## 1. High-level design

```mermaid
flowchart LR
    subgraph People["People"]
        U1["Customers<br>(enquiries)"]
        U2["Staff: recruiters,<br>credit officers"]
        U3["Risk, compliance<br>and audit"]
        U4["Platform team"]
    end

    subgraph Apps["Client applications"]
        CA["Business apps<br>show results beside sources,<br>record approvals"]
    end

    subgraph Platform["Governed agent platform on Azure (EU region)"]
        AGT["Agents A, B, C<br>Microsoft Foundry"]
        GW["Tool gateway<br>API Management"]
        CTRL["Controls: identity, policy,<br>guardrails, tool allow-lists"]
        EVD["Evidence<br>logs and reports"]
    end

    subgraph Biz["Business systems"]
        CRM["CRM"]
        ATS["Applicant tracking"]
        CB["Credit files and bureau"]
    end

    GIT["Git repository<br>manifests, IaC, controls"]

    U1 --> CA
    U2 --> CA
    CA --> AGT
    AGT --> GW
    GW --> CRM
    GW --> ATS
    GW --> CB
    CTRL -.-> AGT
    AGT -.-> EVD
    GW -.-> EVD
    CA -.->|approvals| EVD
    U4 --> GIT
    GIT -->|CI deploys| Platform
    EVD --> U3
```

- **The agent prepares; a person decides.** Agents summarise, classify and flag. Staff make every decision that matters, in the client application.
- **One platform per legal entity.** Musterfirma AG runs Agents A and B; Musterbank AG runs Agent C. Each has its own subscription, policy and evidence ([scenario](01-scenario.md)).
- **Everything is code.** Agents, infrastructure and controls live in Git, and CI deploys them. That is what makes the evidence trustworthy.

## 2. Application

The components of one high-risk agent (Agent C), from the user to the business system.

```mermaid
flowchart TB
    OFF["Credit officer"] --> APP

    subgraph APP["Client application (the organisation's)"]
        UI["Case view:<br>summary beside source documents"]
        APR["Approval step:<br>named reviewer, override, reason"]
    end

    subgraph PRJ["Foundry project: agent-c-credit (one per high-risk agent)"]
        AG["Prompt agent<br>instructions, model, tools<br>own Entra agent identity"]
        GR["Guardrails<br>Prompt Shields, content filters"]
        TC["Tool controls<br>runtime allow-list, deny by default"]
        FS["File search tool"]
        MCPT["MCP tool<br>allowed_tools list,<br>require_approval where it writes"]
    end

    MD["Model deployment<br>gpt-5.4-mini, EU Data Zone,<br>version pinned"]

    subgraph STATE["Agent state (standard setup, own resources)"]
        COS[("Cosmos DB<br>threads")]
        STO[("Storage<br>files")]
        SRCH[("AI Search<br>vectors")]
    end

    subgraph GWAY["Tool gateway"]
        APIM["API Management<br>validate agent token,<br>per-agent tool authorisation,<br>content safety, logging"]
    end

    MCPS["Credit-file MCP server<br>read only"]
    CORE["Core banking and<br>credit bureau"]

    UI -->|Responses API| AG
    AG --> GR --> MD
    AG --> TC
    TC --> FS
    TC --> MCPT
    FS --> SRCH
    FS --> STO
    AG --> COS
    MCPT --> APIM --> MCPS --> CORE
    UI --> APR
```

- **Agents are prompt agents.** Foundry runs them; there is no agent code to host. Their definition (instructions, model, tools) is a manifest in Git ([layer 2](03-architecture.md#layer-2-registry-classification-and-change-control)).
- **Tools are checked twice.** When the agent definition is saved, Azure Policy accepts only approved tools. When the agent runs, the project's tool controls allow only the listed tools ([layer 5](03-architecture.md#layer-5-tools-and-egress)).
- **The client application is part of the control.** It shows source documents next to the summary and records who approved what. Foundry cannot do that for you ([layer 6](03-architecture.md#layer-6-human-oversight)).
- Agents A and B have the same shape with different tools: Agent A uses the CRM, Agent B the applicant tracking system.

## 3. Infrastructure

What the [Bicep and Terraform code](../infra/README.md) deploys for one entity, and what it expects to exist.

```mermaid
flowchart TB
    subgraph SUB["Subscription: agent landing zone (Musterbank AG)"]
        POL["Policy initiative: platform baseline<br>regions, private access, Entra-only,<br>Data Zone deployments, diagnostics"]

        subgraph RG["Resource group: rg-musterbank-agents (Germany West Central)"]
            subgraph VNET["Spoke VNet 10.42.0.0/24"]
                SN1["snet-agents /26<br>delegated to Microsoft.App/environments<br>route 0.0.0.0/0 to hub firewall"]
                SN2["snet-private-endpoints /27"]
            end

            subgraph FA["Foundry account (no public access, no keys)"]
                DEP["Model deployment<br>DataZoneStandard"]
                P1["Project: agent-c-credit<br>tool controls"]
                DPOL["Policy assignments:<br>approved tools, approved models,<br>model eligibility"]
            end

            COS[("Cosmos DB")]
            STO[("Storage")]
            SRCH[("AI Search")]
            KV[("Key Vault")]
            DNS["Private DNS zones x7"]
            LAW[("Log Analytics<br>365 days")]
        end
    end

    subgraph HUB["Hub VNet (central network team)"]
        FW["Azure Firewall<br>FQDN allow-list,<br>no TLS inspection for Entra"]
        APIM["API Management<br>MCP gateway"]
    end

    SN1 -. "agent traffic" .-> FW
    SN2 --- FA
    SN2 --- COS
    SN2 --- STO
    SN2 --- SRCH
    SN2 --- KV
    FA -. "network injection" .- SN1
    VNET <-->|peering| HUB
    FA -. diagnostics .-> LAW
    COS -. diagnostics .-> LAW
    SRCH -. diagnostics .-> LAW
    KV -. diagnostics .-> LAW

    classDef external stroke-dasharray: 5 5
    class HUB,FW,APIM external
```

- **One spoke per entity.** The hub (firewall, API Management, DNS resolution) is owned centrally and is not deployed by this repository. The code creates the spoke side of the peering.
- **Private by default.** Every data resource and the Foundry account have private endpoints and no public network access; policy denies anything else.
- **The agent subnet is decided once.** It must be delegated, /27 or larger, and cannot be resized or swapped later.
- Musterfirma AG has the same layout with two projects (`agent-a-triage`, `agent-b-cv`) and its own address range.

## 4. Network traffic flow

Five kinds of traffic, and which control sees each.

```mermaid
flowchart LR
    subgraph CORP["Corporate network"]
        APP["Client application"]
    end

    subgraph SPOKE["Spoke VNet"]
        PE["Private endpoint<br>Foundry account"]
        PEDATA["Private endpoints<br>Cosmos DB, Storage, AI Search"]
        SNA["Agent subnet<br>data proxy"]
    end

    subgraph MSFT["Microsoft-managed Foundry platform"]
        FE["Foundry endpoint"]
        RT["Agent runtime<br>and tools service"]
        MOD["Model<br>EU Data Zone"]
        BB["Built-in tools on Microsoft backbone<br>code interpreter, function calling"]
    end

    subgraph HUB["Hub VNet"]
        FW["Azure Firewall"]
        APIM["API Management"]
    end

    MCP["MCP servers<br>business systems"]
    PUB["Public endpoints<br>web search, Bing, SharePoint"]
    ENTRA["Microsoft Entra ID"]

    APP -->|"1 inbound, HTTPS"| PE --> FE --> RT
    RT -->|"2 model calls"| MOD
    RT -->|"3 tool calls"| SNA -->|"via UDR"| FW --> APIM --> MCP
    SNA -->|"3a agent state"| PEDATA
    RT -. "4 bypasses your network:<br>allowed only if the tool is approved" .-> PUB
    RT -. "4" .-> BB
    SNA -->|"5 identity, no TLS inspection"| FW --> ENTRA
```

| # | Traffic | Path | Controlled by |
| --- | --- | --- | --- |
| 1 | User request | Client application to the Foundry private endpoint; public access is disabled | C-POL-01, C-NET-01 |
| 2 | Model call | Inside the Foundry platform, processed in the EU Data Zone | C-POL-01, C-MOD-01 ([ADR-0004](adr/0004-region-and-data-zone.md)) |
| 3 | Tool call to a business system | Data proxy in the agent subnet, default route to the hub firewall, API Management, MCP server | C-TOOL-01, C-NET-01, C-ID-01 |
| 3a | Agent state | Data proxy to the private endpoints of Cosmos DB, Storage and AI Search | C-DP-01, C-NET-01 |
| 4 | Built-in tools | Code interpreter and function calling run on Microsoft's backbone; web search, Bing and SharePoint grounding use public endpoints. **Your firewall does not see them.** | C-TOOL-01 (approved tools only), C-POL-01 |
| 5 | Agent platform identity | Agent subnet to Microsoft Entra ID through the firewall, which must allow it without TLS inspection | C-NET-01 |

Sources: [networking deep dive](https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive#how-traffic-flows), [outbound network isolation](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link#set-up-walkthrough-for-outbound-network-isolation), [firewall requirements](https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks#limitations).

## 5. Data flow

Where personal data goes in Agent C's credit pre-screening, and how long it stays.

```mermaid
flowchart LR
    APPL["Applicant data<br>income, debts, documents"] -->|"collected by the bank"| CORE[("Core banking<br>system of record")]
    CORE -->|"read only, via MCP"| AGENT["Agent C"]
    OFF["Credit officer"] -->|"prompt with case reference"| AGENT

    AGENT -->|"prompt and documents"| MOD["Model<br>processed in EU Data Zone"]
    MOD -->|"summary and flags"| AGENT

    AGENT -->|"conversation"| COS[("Cosmos DB threads<br>Germany West Central")]
    AGENT -->|"uploaded files"| STO[("Storage<br>Germany West Central")]
    STO -->|"chunks and embeddings"| SRCH[("AI Search vectors<br>Germany West Central")]

    AGENT -->|"summary"| APP["Client application"]
    APP -->|"decision and reason"| CORE
    APP -->|"approval record"| LAW[("Log Analytics<br>at least 6 months")]
    AGENT -.->|"traces, metadata only<br>unless traceability needs content"| AI[("Application Insights")]

    classDef planned stroke-dasharray: 5 5
    class AI planned
```

| Store | Personal data | Location | Retention rule | Control |
| --- | --- | --- | --- | --- |
| Core banking | Full applicant record | The bank's own | Banking law | Outside scope |
| Model processing | Prompt and documents, transient | EU Data Zone (EU Data Boundary) | Not used to train models; Microsoft's abuse-monitoring terms apply | C-POL-01, [ADR-0004](adr/0004-region-and-data-zone.md) |
| Cosmos DB threads | Conversation content | Same region as the account | **To be set per agent; not yet automated** | C-DP-01 |
| Storage and AI Search | Uploaded files and their vectors | Same region | **To be set per agent; not yet automated** | C-DP-01 |
| Log Analytics | Approval records, platform logs | Same region | 365 days in the example; at least 183 for high-risk | C-LOG-01 |
| Application Insights | Agent traces | Same region | By risk class | C-LOG-01 (planned) |

- **Forbidden inputs are filtered before the agent sees them.** Under the Consumer Credit Directive, special-category and social-network data must not be used in creditworthiness assessment (C-FS-03). The MCP server returns only the fields the assessment may use.
- **Erasure must reach every store.** A GDPR erasure request for an applicant must cover the thread store, files and vectors, not only the system of record. This is a known gap until retention and erasure rules are automated ([infrastructure limits](../infra/README.md#design-notes-and-limits)).

## 6. Identity and access

Every principal, what it may do, and at which scope.

```mermaid
flowchart LR
    subgraph HUMANS["People (Entra groups)"]
        PLAT["Platform admins"]
        DEV["Agent developers"]
        REV["Reviewers<br>(credit officers)"]
        AUD["Auditors"]
    end

    subgraph WORKLOAD["Workload identities"]
        CIP["CI: platform pipeline<br>service principal"]
        CIA["CI: agent pipeline<br>service principal"]
        PMI["Project managed identity"]
        AID["Agent identity<br>(Entra Agent ID, one per agent)"]
        APPID["Client application identity"]
    end

    subgraph SCOPES["Scopes"]
        SUBS["Subscription"]
        PRJ["Foundry project"]
        DATA["Cosmos DB, Storage,<br>AI Search"]
        APIM["API Management<br>tool authorisation"]
        LAW["Log Analytics"]
    end

    PLAT -->|"Owner via PIM, time-bound"| SUBS
    CIP -->|"Contributor, Resource Policy Contributor,<br>RBAC Administrator"| SUBS
    CIA -->|"Foundry User:<br>writes agents, not the project"| PRJ
    DEV -->|"read only (custom role)"| PRJ
    APPID -->|"call agents"| PRJ
    REV -->|"signs in to"| APPID
    PMI -->|"data roles, set by IaC"| DATA
    AID -->|"token for its own tools only"| APIM
    AUD -->|"Log Analytics Reader"| LAW

    classDef planned stroke-dasharray: 5 5
    class DEV,APPID,PLAT,AUD,CIP,REV planned
```

- **Two pipelines, two identities.** The platform pipeline deploys policy and infrastructure with broad rights. The agent pipeline has only *Foundry User* on each project: it can write agents but cannot change the project, so it cannot switch off the tool controls (C-REG-01, [ADR-0005](adr/0005-infrastructure-as-code.md)).
- **Agents have their own identity.** Each agent gets an Entra agent identity with no permissions until granted. The tool gateway validates its token and allows only the tools listed for that agent (C-ID-01, [ADR-0002](adr/0002-per-agent-identity.md)).
- **People do not write agents directly.** Developers get read access through a custom role; changes go through Git and CI.
- **Built today:** the CI agent-pipeline role and the project managed identity's data roles, in the [infrastructure code](../infra/README.md). Human role assignments, the custom read role, the platform pipeline and the client application identity are shown dashed: they are planned or organisation-specific. The platform pipeline's roles are the [deployment prerequisites](../infra/README.md#deploy).

## 7. Security

Trust boundaries, and the controls at each crossing. Threat IDs are from the [OWASP Top 10 for Agentic Applications](04-threat-model.md).

```mermaid
flowchart TB
    subgraph TB1["Untrusted: users and content"]
        USR["User prompts"]
        DOC["Documents and<br>tool responses"]
    end

    subgraph TB2["Trust boundary: agent runtime (Microsoft-managed)"]
        GR["Guardrails<br>Prompt Shields: ASI01"]
        AG["Agent<br>instructions, least agency"]
        TC["Tool allow-lists<br>save-time policy + runtime controls:<br>ASI02, ASI04"]
    end

    subgraph TB3["Trust boundary: organisation network"]
        FW["Firewall<br>FQDN allow-list: ASI02"]
        APIM["Tool gateway<br>token validation, per-agent tool<br>authorisation, content safety:<br>ASI03, ASI06"]
        BIZ["Business systems<br>read-only tools for agents"]
    end

    subgraph TB4["Trust boundary: human decision"]
        HO["Named reviewer<br>sees sources, can override:<br>ASI08, ASI09"]
    end

    subgraph PLANE["Platform controls, around everything"]
        ID["Entra agent identity<br>ASI03, ASI07"]
        POL["Azure Policy<br>ASI04, ASI05, ASI10"]
        REG["Registry, CI-only changes,<br>drift detection: ASI10"]
        EV["Evidence and monitoring<br>ASI08, ASI10"]
    end

    USR --> GR --> AG
    DOC --> GR
    AG --> TC --> FW --> APIM --> BIZ
    BIZ -->|responses are untrusted| DOC
    AG --> HO
    PLANE -.- TB2
    PLANE -.- TB3
```

| Boundary | What crosses it | Main risk | Controls |
| --- | --- | --- | --- |
| User to agent | Prompts | Goal hijack, prompt injection (ASI01) | C-MOD-01 guardrails, C-LIT-01 |
| Content to agent | Documents, tool responses | Indirect injection, poisoning (ASI01, ASI06) | C-MOD-01, gateway content safety |
| Agent to tools | Tool calls | Tool misuse, excessive agency (ASI02) | C-TOOL-01, C-ID-01, C-NET-01 |
| Agent to network | Outbound traffic | Exfiltration, unapproved destinations | C-NET-01, C-POL-01 |
| Agent to decision | Recommendations | Over-trust, cascading errors (ASI08, ASI09) | C-HO-01, C-ADM-01 |
| Anyone to platform | Configuration changes | Rogue or unregistered agents (ASI10) | C-REG-01, C-POL-01 |

**Defence in depth.** No single control is trusted alone. For example, an unapproved web-search tool is stopped three times: Azure Policy refuses to save it, the project's tool controls refuse to run it, and the agent manifest check in CI refuses to deploy it (planned for Phase 6).

## 8. Change control

How a change reaches production, and how unapproved changes are found.

```mermaid
flowchart LR
    DEVX["Developer"] -->|"pull request"| PR["Pull request<br>agent manifest, IaC,<br>controls, config"]

    subgraph CI["CI checks (GitHub Actions)"]
        C1["Platform config check<br>tool lists aligned"]
        C2["Bicep build,<br>Terraform validate"]
        C3["Control matrix check"]
        C4["agentgov check<br>manifest vs risk class"]
    end

    PR --> C1
    PR --> C2
    PR --> C3
    PR --> C4
    C1 & C2 & C3 & C4 --> REVIEW["Review and approval<br>owner + second person"]
    REVIEW -->|merge| MAIN["main branch"]

    MAIN --> DPLAT["Platform pipeline<br>policy, network, Foundry"]
    MAIN --> DAGT["Agent pipeline<br>create agent version"]
    DPLAT --> AZ["Azure"]
    DAGT --> AZ
    AZ --> POLICY{"Azure Policy<br>approved tools?"}
    POLICY -->|no| BLOCK["Save blocked"]
    POLICY -->|yes| LIVE["Agent version live"]

    DRIFT["Scheduled drift check<br>deployed vs Git,<br>Entra inventory vs manifests"] --> AZ
    DRIFT -->|difference| INC["Incident"]
    LIVE -.-> EVD[("Evidence:<br>who changed what, when")]

    classDef planned stroke-dasharray: 5 5
    class C4,DAGT,DRIFT,INC,DPLAT planned
```

- **Built today:** checks C1 to C3 run on every pull request in this repository. Adopters should also protect the main branch so that a merge needs passing checks and a second reviewer.
- **Planned (Phase 6):** the agent manifest check (`agentgov check`), the agent pipeline, the platform deployment pipeline, and the scheduled drift check. Until then, deployment is manual, as described in the [infrastructure guide](../infra/README.md#deploy).
- **Policy is the last gate.** Even if a pipeline is misconfigured, Azure Policy refuses to save an agent with an unapproved tool.

## 9. Governance and evidence

How a legal duty becomes a control, and what proves the control works.

```mermaid
flowchart LR
    subgraph LAW["Obligations"]
        L1["EU AI Act"]
        L2["GDPR"]
        L3["DORA (financial entities)"]
        L4["Consumer Credit Directive"]
        L5["NIS2, where it applies"]
    end

    CLS["Classification<br>risk class and role per agent<br>(docs/02)"]

    subgraph CTRL["Control matrix (governance/controls.yaml)"]
        CM["22 controls<br>legal basis kept apart<br>from good practice"]
    end

    subgraph MECH["Mechanisms"]
        M1["Azure Policy"]
        M2["Entra agent identity"]
        M3["Tool controls, gateway"]
        M4["Client approval step"]
        M5["CI checks"]
    end

    subgraph EVID["Evidence"]
        E1["Policy compliance state"]
        E2["Sign-in and audit logs"]
        E3["Traces and gateway logs"]
        E4["Approval and override records"]
        E5["Git history, CI results"]
    end

    RPT["Evidence pack<br>agentgov report"]
    AUDX["Auditor, supervisor,<br>works council"]

    LAW --> CLS --> CM
    LAW --> CM
    CM --> M1 --> E1
    CM --> M2 --> E2
    CM --> M3 --> E3
    CM --> M4 --> E4
    CM --> M5 --> E5
    E1 & E2 & E3 & E4 & E5 --> RPT --> AUDX

    classDef planned stroke-dasharray: 5 5
    class RPT planned
```

- **The control matrix is the hinge.** Each control cites only the articles that bind it, names the mechanism that implements it, and lists the evidence that proves it ([control matrix](05-control-matrix.md)).
- **Classification decides which controls apply.** A high-risk agent gets the provider, deployer, oversight and logging controls; others get the baseline ([classification guide](02-risk-classification.md)).
- **The evidence pack is planned.** `agentgov report` (Phase 6) will collect the evidence per agent into one report. Until then, each source is queried on its own.

## Sources

The diagrams summarise the sources cited in the [architecture](03-architecture.md#sources), the [threat model](04-threat-model.md), the [control matrix](05-control-matrix.md) and the [infrastructure guide](../infra/README.md#sources). Network paths in view 4 were checked on 2026-11-23 against the Microsoft Learn pages linked under that view.
