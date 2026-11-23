<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# 6. Architecture views

> **As-of date: 2026-11-23.** These diagrams show the reference design for the fictional [Musterfirma Gruppe](01-scenario.md). They match the [architecture](03-architecture.md), the [control matrix](05-control-matrix.md) and the [infrastructure code](../infra/README.md).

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

**How to read the diagrams.** A **solid** box is built by this repository today: the policy, network, Foundry platform and logs in [`infra/`](../infra/README.md), and the checks in CI. A **dashed** box is either **planned** (mostly the agents and the `agentgov` tool, in Phase 6) or **owned outside this repository** (the hub network, API Management, the client applications and the business systems).

## 1. High-level design

```mermaid
flowchart LR
    subgraph People["People"]
        U1["Customers<br>(enquiries)"]
        U2["Staff: recruiters,<br>credit officers"]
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
    GIT -->|"deploys platform (manual today)"| CTRL
    GIT -.->|"deploys agents (Phase 6)"| AGT

    classDef planned stroke-dasharray: 5 5
    class CA,AGT,RPT,GW,CRM,ATS,CB planned
```

- **The agent prepares; a person decides.** Agents summarise, classify and flag. Staff make every decision that matters, in the client application.
- **One platform per legal entity.** Musterfirma AG runs Agents A and B; Musterbank AG runs Agent C. Each has its own subscription, policy and logs ([scenario](01-scenario.md)).
- **Everything is code.** Platform, controls and (from Phase 6) agents live in Git. That is what makes the evidence trustworthy.
- **Built today:** the platform and its controls. The agents, the evidence report and the client-side approval step come in Phase 6; the gateway, client applications and business systems belong to the adopting organisation.

## 2. Application

The components of one high-risk agent (Agent C), from the user to the business system.

```mermaid
flowchart TB
    OFF["Credit officer"] --> UI

    subgraph APP["Client application (the organisation's)"]
        UI["Case view:<br>summary beside source documents"]
        APR["Approval step:<br>named reviewer, override, reason"]
    end

    subgraph PRJ["Foundry project: agent-c-credit (one per high-risk agent)"]
        AG["Prompt agent<br>instructions, model, tools<br>own Entra agent identity"]
        GR["Guardrails<br>Prompt Shields, content filters"]
        TC["Tool controls<br>runtime allow-list, deny by default"]
        FS["File search tool"]
        MCPT["MCP tool<br>non-empty allowed_tools;<br>require_approval: never<br>(read only)"]
    end

    MD["Model deployment<br>gpt-5.4-mini, EU Data Zone,<br>version pinned"]

    subgraph STATE["Agent state (standard setup, own resources)"]
        COS[("Cosmos DB<br>threads")]
        STO[("Storage<br>files")]
        SRCH[("AI Search<br>vectors")]
    end

    APIM["API Management<br>validate agent token,<br>per-agent tool authorisation,<br>content safety, logging"]
    MCPS["Credit-bureau MCP server<br>read only"]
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

    classDef planned stroke-dasharray: 5 5
    class OFF,UI,APR,AG,GR,FS,MCPT,APIM,MCPS,CORE planned
```

- **Built today:** the project with its tool controls, the model deployment and the agent-state resources. The agent itself, its guardrail settings and its tools come in Phase 6. The client application, API Management and the business systems belong to the organisation.
- **Agents are prompt agents.** Foundry runs them; there is no agent code to host. Their definition (instructions, model, tools) will be a manifest in Git ([layer 2](03-architecture.md#layer-2-registry-classification-and-change-control)).
- **Tools are checked twice.** When the agent definition is saved, Azure Policy accepts only approved tools. When the agent runs, the project's tool controls allow only the listed tools ([layer 5](03-architecture.md#layer-5-tools-and-egress)).
- **Approval depends on the tool.** The default for MCP tools is `require_approval: always`. This credit-bureau tool only reads, so it is set to `never`; a tool that writes keeps approval on, and the client application puts a named person in that step.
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
            LAW[("Log Analytics<br>365 days, Entra-only,<br>public endpoint")]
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
- **Private by default.** The Foundry account and every data resource have private endpoints and no public network access; policy denies anything else. The exception is the Log Analytics workspace: its endpoints stay public, with Entra-only access, because Azure Monitor private link is not included yet.
- **The agent subnet is decided once.** It must be delegated, /27 or larger, and cannot be resized or swapped later.
- **Not yet covered:** diagnostic settings on the Storage account, and customer-managed keys (Microsoft-managed keys are used throughout). See the [infrastructure limits](../infra/README.md#design-notes-and-limits).
- Musterfirma AG has the same layout with two projects (`agent-a-triage`, `agent-b-cv`) and its own address range.

## 4. Network traffic flow

Five kinds of traffic, and which control sees each.

```mermaid
flowchart LR
    APP["Client application<br>corporate network"]

    subgraph SPOKE["Spoke VNet"]
        PE["Private endpoint<br>Foundry account"]
        PEDATA["Private endpoints<br>Cosmos DB, Storage, AI Search"]
        SNA["Agent subnet<br>data proxy (one per project)"]
    end

    subgraph MSFT["Microsoft-managed Foundry platform"]
        FE["Foundry endpoint"]
        RT["Agent runtime<br>and tools service"]
        MOD["Model<br>EU Data Zone"]
        CIS["Code interpreter sandbox<br>no outbound requests"]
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
    RT -->|"3 tool calls"| SNA
    SNA -->|"3 via route to firewall"| FW
    FW -->|"3"| APIM --> MCP
    SNA -->|"3a agent state"| PEDATA
    RT -. "4 not through your network;<br>only if the tool is approved" .-> PUB
    RT -. "4" .-> CIS
    SNA -->|"5 identity, no TLS inspection"| FW
    FW -->|"5"| ENTRA

    classDef external stroke-dasharray: 5 5
    class APP,HUB,FW,APIM,MCP external
```

| # | Traffic | Path | Controlled by |
| --- | --- | --- | --- |
| 1 | User request | Client application to the Foundry private endpoint; public access is disabled | C-POL-01, C-NET-01 |
| 2 | Model call | Inside the Foundry platform, processed in the EU Data Zone | C-POL-01, C-MOD-01 ([ADR-0004](adr/0004-region-and-data-zone.md)) |
| 3 | Tool call to a business system | The project's data proxy in the agent subnet, default route to the hub firewall, API Management, MCP server | C-TOOL-01, C-NET-01, C-ID-01 |
| 3a | Agent state | Data proxy to the private endpoints of Cosmos DB, Storage and AI Search | C-DP-01, C-NET-01 |
| 4 | Built-in tools | Web search, Bing and SharePoint grounding use public endpoints. Code interpreter runs on Microsoft's backbone in a sandbox that cannot make outbound requests. **Your firewall does not see these.** | C-TOOL-01 (approved tools only), C-POL-01 |
| 5 | Agent platform identity | Agent subnet to Microsoft Entra ID through the firewall, which must allow it without TLS inspection | C-NET-01 |

- **Function calling is not a network path.** Microsoft lists it with the backbone tools, but the model only returns the function name and arguments. The **client application** runs the function, in its own network, under its own controls.
- **Also allow, when added:** DNS resolution for the private zones from the agent subnet, and the Application Insights ingestion endpoints (for example `*.in.applicationinsights.azure.com`) once agent tracing is enabled.

Sources: [networking deep dive](https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive#how-traffic-flows), [outbound network isolation](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link#set-up-walkthrough-for-outbound-network-isolation), [firewall requirements](https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks#limitations), [code interpreter sandbox](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/code-interpreter#sandboxed-execution-environment).

## 5. Data flow

Where personal data goes in Agent C's credit pre-screening, and how long it stays.

```mermaid
flowchart LR
    APPL["Applicant data<br>income, debts, documents"] -->|"collected by the bank"| CORE[("Core banking<br>system of record")]
    CORE --> MCPS["Credit-bureau MCP server<br>allowed fields only"]
    MCPS --> APIM["API Management"]
    APIM -->|"tool text checked"| CS["Azure AI Content Safety<br>EU region"]
    APIM -.->|"gateway logs"| GWL[("Gateway logs")]
    APIM -->|"read only"| AGENT["Agent C"]
    OFF["Credit officer"] -->|"prompt with case reference"| APP["Client application"]
    APP --> AGENT

    AGENT -->|"prompt and documents"| MOD["Model<br>processed in EU Data Zone"]
    MOD -->|"summary and flags"| AGENT

    AGENT -->|"conversation"| COS[("Cosmos DB threads<br>Germany West Central")]
    AGENT -->|"uploaded files"| STO[("Storage<br>Germany West Central")]
    STO -->|"chunks and embeddings"| SRCH[("AI Search vectors<br>Germany West Central")]

    AGENT -->|"summary"| APP
    APP -->|"decision and reason"| CORE
    APP -->|"approval record"| LAW[("Log Analytics<br>365 days")]
    AGENT -.->|"traces, metadata only<br>unless traceability needs content"| AI[("Application Insights")]

    classDef planned stroke-dasharray: 5 5
    class APPL,CORE,MCPS,APIM,CS,GWL,AGENT,OFF,APP,AI planned
```

| Store or processor | Personal data | Location | Retention rule | Control |
| --- | --- | --- | --- | --- |
| Core banking | Full applicant record | The bank's own | Banking law | Outside scope |
| Azure AI Content Safety (used by the gateway) | Tool request and response text, transient | Choose an EU region | Per its service terms | C-MOD-01, C-TP-01 |
| API Management gateway logs | Tool payloads, if body logging is on | Same region as the gateway | Metadata only unless needed; set per risk class | C-DP-01, C-LOG-01 |
| Model processing | Prompt and documents, transient | EU Data Zone (EU Data Boundary) | Not used to train models; Microsoft's abuse-monitoring terms apply | C-POL-01, [ADR-0004](adr/0004-region-and-data-zone.md) |
| Cosmos DB threads | Conversation content | Same region as the account | **To be set per agent; not yet automated** | C-DP-01 |
| Storage and AI Search | Uploaded files and their vectors | Same region | **To be set per agent; not yet automated** | C-DP-01 |
| Log Analytics | Approval records, platform logs | Same region | 365 days in the example; at least 183 for high-risk | C-LOG-01 |
| Application Insights | Agent traces | Same region | By risk class | C-LOG-01 (planned) |

- **Forbidden inputs are filtered before the agent sees them.** Under the Consumer Credit Directive, special-category and social-network data must not be used in creditworthiness assessment (C-FS-03). The MCP server returns only the fields the assessment may use.
- **Erasure must reach every store.** A GDPR erasure request for an applicant must cover the thread store, files, vectors and gateway logs, not only the system of record. This is a known gap until retention and erasure rules are automated ([infrastructure limits](../infra/README.md#design-notes-and-limits)).
- **Keys:** all stores use Microsoft-managed encryption keys. Customer-managed keys are not included.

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
        AGS["Single agent"]
        DATA["Cosmos DB, Storage,<br>AI Search"]
        APIM["API Management<br>tool authorisation"]
        LAW["Log Analytics"]
    end

    PLAT -->|"Owner via PIM, time-bound"| SUBS
    CIP -->|"Contributor, Resource Policy Contributor,<br>RBAC Administrator"| SUBS
    CIA -->|"Foundry User:<br>writes agents, not the project<br>(role built; pipeline Phase 6)"| PRJ
    DEV -->|"read only (custom role)"| PRJ
    APPID -->|"Foundry Agent Consumer:<br>call this agent only"| AGS
    REV -->|"signs in to"| APPID
    PMI -->|"data roles, set by IaC"| DATA
    AID -->|"token for its own tools only"| APIM
    AUD -->|"Log Analytics Reader"| LAW

    classDef planned stroke-dasharray: 5 5
    class PLAT,DEV,REV,AUD,CIP,AID,APPID,AGS,APIM planned
```

- **Two pipelines, two identities.** The platform pipeline deploys policy and infrastructure with broad rights; consider an ABAC condition that limits which roles it may assign. The agent pipeline has only *Foundry User* on each project: it can write agents but cannot change the project, so it cannot switch off the tool controls (C-REG-01, [ADR-0005](adr/0005-infrastructure-as-code.md)).
- **Calling an agent is not writing one.** The client application gets *Foundry Agent Consumer*, the least-privileged role for calling agents, assigned on the single agent it uses. *Foundry User* would also let it write agents. An agent-scope assignment does not isolate the project's files: a caller can reference any file in the project, so use separate projects where callers must not share files ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-endpoint-authorization#microsoft-entra-endpoint-access)).
- **Agents have their own identity.** Foundry creates an Entra agent identity with each agent (Phase 6), with no permissions until granted. The tool gateway validates its token and allows only the tools listed for that agent (C-ID-01, [ADR-0002](adr/0002-per-agent-identity.md)).
- **People do not write agents directly.** Developers get read access through a custom role; changes go through Git and CI.
- **Built today:** the CI agent-pipeline role assignment and the project managed identity's data roles, in the [infrastructure code](../infra/README.md). Everything dashed is planned or organisation-specific; the platform pipeline's roles are the [deployment prerequisites](../infra/README.md#deploy).

## 7. Security

Trust boundaries, and the controls at each crossing. Threat IDs are from the [OWASP Top 10 for Agentic Applications](04-threat-model.md), as mapped in the [control matrix](05-control-matrix.md).

```mermaid
flowchart LR
    subgraph TB1["Untrusted input"]
        USR["User prompts"]
        DOC["User-supplied documents"]
    end

    subgraph TB2["Boundary: agent runtime (Microsoft-managed)"]
        GR["Guardrails<br>Prompt Shields: ASI01, ASI06"]
        AG["Agent<br>instructions, least agency"]
        TC["Tool allow-lists<br>save-time policy + runtime controls:<br>ASI01, ASI02, ASI04, ASI05"]
    end

    subgraph TB3["Boundary: organisation network"]
        FW["Firewall<br>FQDN allow-list: ASI02"]
        APIM["Tool gateway<br>token validation, per-agent tool<br>authorisation, content safety:<br>ASI01, ASI02, ASI03, ASI06"]
        BIZ["Business systems<br>read-only tools for agents"]
    end

    subgraph TB4["Boundary: human decision"]
        HO["Named reviewer<br>sees sources, can override:<br>ASI08, ASI09"]
    end

    USR --> GR
    DOC --> GR
    GR --> AG --> TC --> FW --> APIM --> BIZ
    BIZ -->|"responses: untrusted"| APIM
    APIM -->|"checked by the gateway;<br>MCP responses are not<br>scanned by guardrails"| AG
    AG --> HO

    classDef planned stroke-dasharray: 5 5
    class GR,AG,FW,APIM,BIZ,HO planned
```

Platform controls apply around all four boundaries: **Entra agent identity** (ASI03, ASI07), **Azure Policy** (ASI04, ASI05, ASI10), the **registry with CI-only changes and drift detection** (ASI10), and **evidence and monitoring** (ASI08, ASI10). The tool allow-lists are built today; the other boxes arrive with the agents or belong to the organisation.

| Boundary | What crosses it | Main risk | Controls |
| --- | --- | --- | --- |
| User to agent | Prompts, uploaded documents | Goal hijack, prompt injection (ASI01) | C-MOD-01 guardrails, C-TOOL-01, C-HO-01 |
| Business system to agent | Tool responses | Indirect injection, poisoning (ASI01, ASI06) | Gateway content safety (C-MOD-01) |
| Agent to tools | Tool calls | Tool misuse, excessive agency, code execution (ASI02, ASI05) | C-TOOL-01, C-ID-01, C-NET-01 |
| Agent to network | Outbound traffic | Exfiltration, unapproved destinations | C-NET-01, C-POL-01 |
| Agent to decision | Recommendations | Over-trust, cascading errors (ASI08, ASI09) | C-HO-01, C-ADM-01, C-LIT-01 |
| Anyone to platform | Configuration changes | Rogue or unregistered agents (ASI10) | C-REG-01, C-POL-01 |

**Defence in depth.** No single control is trusted alone. An unapproved web-search tool, for example, meets three gates in order: the agent manifest check in CI refuses to deploy it (planned, Phase 6), Azure Policy refuses to save it, and the project's tool controls refuse to run it.

## 8. Change control

How a change reaches production, and how unapproved changes are found.

```mermaid
flowchart LR
    DEVX["Developer"] -->|"pull request"| PR["Pull request<br>agent manifest, IaC,<br>controls, config"]

    subgraph CHECKS["CI checks (GitHub Actions)"]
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
    DAGT --> POLICY{"Azure Policy<br>approved tools?"}
    POLICY -->|no| BLOCK["Save blocked"]
    POLICY -->|yes| LIVE["Agent version live"]

    DRIFT["Scheduled drift check<br>deployed vs Git,<br>Entra inventory vs manifests"] -->|reads| AZ
    DRIFT -->|difference| INC["Incident"]
    LIVE -.-> EVD[("Evidence:<br>who changed what, when")]

    classDef planned stroke-dasharray: 5 5
    class C4,REVIEW,DPLAT,DAGT,POLICY,BLOCK,LIVE,DRIFT,INC,EVD planned
```

- **Built today:** checks C1 to C3 run on every pull request in this repository.
- **Adopter-owned:** branch protection that requires passing checks and a second reviewer before merge.
- **Planned (Phase 6):** the agent manifest check (`agentgov check`), the agent pipeline, the platform deployment pipeline, and the scheduled drift check. Until then, the platform is deployed by hand, as described in the [infrastructure guide](../infra/README.md#deploy).
- **Policy is the last gate for agents.** Even if a pipeline is misconfigured, Azure Policy refuses to save an agent with an unapproved tool. The policy itself is built today; it is dashed here because there are no agents to check yet.

## 9. Governance and evidence

How a legal duty becomes a control, and what proves the control works.

```mermaid
flowchart LR
    subgraph OBL["Obligations"]
        L1["EU AI Act"]
        L2["GDPR"]
        L3["DORA (financial entities)"]
        L4["Consumer Credit Directive"]
        L5["NIS2, where it applies"]
    end

    CLS["Classification<br>risk class and role per agent<br>(docs/02)"]
    CM["Control matrix<br>22 controls, legal basis<br>kept apart from good practice"]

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

    OBL --> CLS --> CM
    OBL --> CM
    CM --> M1 --> E1
    CM --> M2 --> E2
    CM --> M3 --> E3
    CM --> M4 --> E4
    CM --> M5 --> E5
    E1 & E2 & E3 & E4 & E5 --> RPT --> AUDX

    classDef planned stroke-dasharray: 5 5
    class M2,M4,E2,E3,E4,RPT planned
```

- **The control matrix is the hinge.** Each control cites only the articles that bind it, names the mechanism that implements it, and lists the evidence that proves it ([control matrix](05-control-matrix.md)).
- **Classification decides which controls apply.** A high-risk agent gets the provider, deployer, oversight and logging controls; others get the baseline ([classification guide](02-risk-classification.md)).
- **Built today:** policy and its compliance state, the project tool controls, and the CI checks with their history. Agent identities, traces, gateway logs, approval records and the evidence pack (`agentgov report`) arrive with the agents in Phase 6.

## Sources

The diagrams summarise the sources cited in the [architecture](03-architecture.md#sources), the [threat model](04-threat-model.md), the [control matrix](05-control-matrix.md) and the [infrastructure guide](../infra/README.md#sources). Checked on 2026-11-23 against Microsoft Learn: the network paths in view 4 (pages linked under that view), [guardrail intervention points](https://learn.microsoft.com/azure/foundry/guardrails/intervention-points) for view 7, and [Foundry RBAC](https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry) for view 6.
