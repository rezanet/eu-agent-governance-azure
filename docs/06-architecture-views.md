<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# 6. Architecture views

> **Solid is built, dashed is planned or owned elsewhere. The gaps are drawn, not hidden.**
>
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
| [10. Resilience and exit](#10-resilience-and-exit) | What happens when a region, a resource or the provider fails, and how do we leave? | Business continuity, DORA, supervisors |
| [11. Environments and promotion](#11-environments-and-promotion) | How do changes move from sandbox to production? | Platform and DevOps teams |
| [12. Incident response](#12-incident-response) | What do we do when an agent misbehaves, and whom do we tell by when? | Security operations, legal, compliance |

**How to read the diagrams.** A **solid** box is built by this repository today, as code or as a check: the policy, network, Foundry platform and logs in [`infra/`](../infra/README.md), and the checks in CI. A **dashed** box is either **planned** or needs the adopter's Azure subscription (running agents, pipelines with credentials) or **owned outside this repository** (the hub network, API Management, the client applications, the business systems, and the organisation's own processes and people).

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
    GIT -.->|"deploys agents (adopter pipeline)"| AGT

    classDef planned stroke-dasharray: 5 5
    class CA,AGT,GW,CRM,ATS,CB planned
```

- **The agent prepares; a person decides.** Agents summarise, classify and flag. Staff make every decision that matters, in the client application.
- **One platform per legal entity.** Musterfirma AG runs Agents A and B; Musterbank AG runs Agent C. Each has its own subscription, policy and logs ([scenario](01-scenario.md)).
- **Everything is code.** Platform, controls and agent manifests live in Git. That is what makes the evidence trustworthy.
- **Built today:** the platform and its controls, the agent manifests with their CI check, and the evidence report. Deploying the agents is a CI pipeline step that adopters run with their own credentials; the gateway, client applications and business systems belong to the adopting organisation.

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
    TC --> MCPT
    AG --> COS
    AG --> STO
    AG --> SRCH
    MCPT --> APIM --> MCPS --> CORE
    UI --> APR

    classDef planned stroke-dasharray: 5 5
    class OFF,UI,APR,AG,GR,MCPT,APIM,MCPS,CORE planned
```

- **Built today:** the project with its tool controls, the model deployment and the agent-state resources, and the agent's definition as a [manifest](../agents/agent-c-credit/manifest.yaml) that `agentgov render` turns into the Foundry definition. Deploying it, and its guardrail settings, need the adopter's subscription. The client application, API Management and the business systems belong to the organisation.
- **Agents are prompt agents.** Foundry runs them; there is no agent code to host. Their definition (instructions, model, tools) is a [manifest in Git](../agents/README.md) ([layer 2](03-architecture.md#layer-2-registry-classification-and-change-control)).
- **Tools are checked twice.** When the agent definition is saved, Azure Policy accepts only approved tools. When the agent runs, the project's tool controls allow only the listed tools ([layer 5](03-architecture.md#layer-5-tools-and-egress)).
- **Approval depends on the tool.** The default for MCP tools is `require_approval: always`. This credit-bureau tool only reads, so it is set to `never`; a tool that writes keeps approval on, and the client application puts a named person in that step.
- **The client application is part of the control.** It shows source documents next to the summary and records who approved what. Foundry cannot do that for you ([layer 6](03-architecture.md#layer-6-human-oversight)).
- Agents A and B have the same shape with different tools: Agent A uses the CRM, Agent B the applicant tracking system.

## 3. Infrastructure

What the [Bicep and Terraform code](../infra/README.md) deploys for one entity, and what it expects to exist.

```mermaid
flowchart TB
    subgraph SUB["Subscription: agent landing zone (Musterbank AG)"]
        POL["Policy initiative: platform baseline<br>regions, private access, no keys on Foundry,<br>Data Zone deployments, diagnostics"]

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

- **Forbidden inputs are filtered before the agent sees them.** Under the Consumer Credit Directive, special-category and social-network data must not be used in creditworthiness assessment (C-FS-03). For structured data, the MCP server returns only the fields the assessment may use. Raw documents are harder: a payslip or bank statement can reveal religion (church tax), trade-union membership or health payments, and field filtering does not work on a PDF. So Agent C should receive documents only after extraction or redaction behind the MCP server, and its users should not upload files to it directly. Neither is built yet; C-FS-03 records the gap.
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
    CIA -->|"Foundry User:<br>writes agents, not the project<br>(role built; pipeline is the adopter's)"| PRJ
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
- **Agents have their own identity.** Foundry creates an Entra agent identity when an agent is deployed, with no permissions until granted. The tool gateway validates its token and allows only the tools listed for that agent (C-ID-01, [ADR-0002](adr/0002-per-agent-identity.md)).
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

**Defence in depth.** No single control is trusted alone. An unapproved web-search tool, for example, meets three gates in order: the agent manifest check fails the pull request, Azure Policy refuses to save it, and the project's tool controls refuse to run it.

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
    class REVIEW,DPLAT,DAGT,POLICY,BLOCK,LIVE,DRIFT,INC,EVD planned
```

- **Built today:** checks C1 to C4 run on every pull request in this repository; C4 is [`agentgov check`](../agents/README.md#what-check-verifies). The `agentgov deploy` command exists for the agent pipeline.
- **Adopter-owned:** branch protection that requires passing checks and a second reviewer before merge.
- **Adopter's pipelines:** the agent and platform deployment pipelines need Azure credentials, so they are not part of this repository's CI. The platform is deployed as described in the [infrastructure guide](../infra/README.md#deploy). The scheduled drift check is planned.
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
    CM["Control matrix<br>23 controls, legal basis<br>kept apart from good practice"]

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
    class M2,M4,E2,E3,E4 planned
```

- **The control matrix is the hinge.** Each control cites only the articles that bind it, names the mechanism that implements it, and lists the evidence that proves it ([control matrix](05-control-matrix.md)).
- **Classification decides which controls apply.** A high-risk agent gets the provider, deployer, oversight and logging controls; others get the baseline ([classification guide](02-risk-classification.md)).
- **Built today:** policy and its compliance state, the project tool controls, the CI checks with their history, and the evidence pack ([`agentgov report`](../agents/README.md#what-the-evidence-pack-shows-and-what-it-does-not)), built from the repository. Agent identities, traces, gateway logs and approval records exist once agents run; the pack lists them for the auditor to attach.

## 10. Resilience and exit

What fails, what survives, and how the service continues. Based on Microsoft's [Foundry Agent Service disaster-recovery guidance](https://learn.microsoft.com/azure/foundry/how-to/agent-service-disaster-recovery) for the standard setup used here.

```mermaid
flowchart LR
    GIT["Git repository<br>IaC and agent definitions"]

    subgraph PRI["Primary: Germany West Central"]
        FA1["Foundry account<br>projects, agents"]
        ST1[("Cosmos DB, Storage,<br>AI Search: agent state")]
    end

    subgraph SEC["Standby: second EU region, e.g. Sweden Central"]
        FA2["Standby Foundry account<br>networking only, no projects"]
        ST2[("Agent state resources<br>pre-provisioned or on demand")]
    end

    BK[("Cosmos DB point-in-time<br>backup")]
    CLI["Client applications<br>point to the active agent endpoint"]
    TOOLS["Tools and knowledge stores<br>gateway, MCP servers, hub:<br>fail over first"]
    MAN["Fallback: staff work<br>without the agent"]
    EXIT["Exit: another provider<br>or a manual process"]

    ST1 -. "continuous backup" .-> BK
    TOOLS -. "0 first" .-> FA2
    GIT -->|"1 create projects<br>and state resources"| FA2
    GIT -->|"2 redeploy agents<br>(new IDs)"| FA2
    FA2 --- ST2
    CLI --> FA1
    CLI -. "3 new endpoint<br>and agent IDs" .-> FA2
    FA1 -. "region down or<br>agent stopped" .-> MAN
    GIT -. "definitions are portable;<br>export state" .-> EXIT

    classDef planned stroke-dasharray: 5 5
    class SEC,FA2,ST2,BK,CLI,TOOLS,MAN,EXIT planned
```

| Scenario | Recovery | Data loss | Source |
| --- | --- | --- | --- |
| Region outage | First fail over the tools and knowledge stores the agents need (gateway, MCP servers, hub). Then, in the standby account, create the projects and state resources from IaC and redeploy the agents from Git. Agents get new IDs; clients switch to the new endpoint and IDs, or a client-facing gateway, if you use one, routes them | Earlier conversations are not available in the standby; conversations held there are lost after failing back | [Platform outage recovery](https://learn.microsoft.com/azure/foundry/how-to/agent-service-platform-disaster-recovery#complete-regional-outage) |
| Agent deleted | Redeploy from Git, minutes. The agent gets a new ID; update the clients | State kept up to the deletion | [Resource and data loss recovery](https://learn.microsoft.com/azure/foundry/how-to/agent-service-operator-disaster-recovery) |
| Conversation thread deleted | Not recoverable | That thread | Same |
| Cosmos DB account deleted | Point-in-time restore to the same name, 10+ minutes | State kept up to the deletion | Same |
| Foundry account deleted | Recover the account within 48 hours, then rebuild projects and private endpoints from IaC and redeploy the agents (new IDs); 30+ minutes. After 48 hours the account cannot be recovered | All threads and files in every project, **even after recovery** | Same |
| Provider exit | Move agent definitions and tools to another platform, or return to a manual process | Export what must be kept before leaving | DORA Art. 28(8) |

- **One project is the recovery unit.** Recovery objectives (how long the agent may be down, how much conversation history may be lost) are set per agent, by its business owner.
- **Recovery is redeployment, not restore.** Microsoft's guidance is to keep agent definitions as code and redeploy them. That is also why this repository keeps both the platform and the [agent manifests](../agents/README.md) in Git.
- **The fallback is people.** For every agent in this design a person already makes the decision, so the business can continue without the agent. Credit officers assess applications by hand; recruiters read CVs. Plan the capacity for that.
- **For financial entities this is a legal duty.** DORA requires continuity plans, tested recovery, backups and, for critical or important functions, an exit strategy (control C-FS-04).
- **Fail over in dependency order.** Microsoft advises not to fail over an agent until the tools and knowledge stores it needs have failed over. Here that means the hub network, the tool gateway and the MCP servers come first.
- **Not built yet:** the standby region, Cosmos DB continuous backup and failover settings, and the recovery runbook. To use a standby region, it must be in `allowedLocations` in the [platform configuration](../infra/README.md#the-configuration-contract): `musterfirma.json` already allows Sweden Central; `musterbank.json` would need it added. EU Data Zone processing is unchanged.

## 11. Environments and promotion

How the same code moves from experiment to production.

```mermaid
flowchart LR
    GIT["Git: one set of templates<br>and agent manifests"]

    subgraph SBX["Sandbox subscription"]
        S1["Policy: Audit<br>synthetic data only<br>developers may experiment"]
    end

    subgraph TST["Test subscription"]
        T1["Policy: Deny<br>synthetic or anonymised data<br>CI-only changes"]
        EVAL["Robustness and<br>tool-misuse tests"]
    end

    subgraph PRD["Production subscription"]
        P1["Policy: Deny<br>real personal data<br>CI-only changes"]
    end

    GIT -->|"config: musterbank-sandbox.json"| S1
    GIT -->|"config: musterbank-test.json"| T1
    T1 --> EVAL
    EVAL -->|"pass + approval"| GATE{"Release<br>approval"}
    GATE -->|"config: musterbank.json"| P1

    classDef planned stroke-dasharray: 5 5
    class SBX,S1,TST,T1,EVAL,GATE,P1 planned
```

| Environment | Purpose | Data | Policy effect | Who changes agents | Gate to the next |
| --- | --- | --- | --- | --- | --- |
| Sandbox | Try prompts, tools and models | Synthetic only | `Audit` | Developers | Pull request |
| Test | Prove the release: robustness, tool misuse, out-of-scope requests (C-TST-01) | Synthetic or anonymised | `Deny` | CI only | Tests pass and an owner approves |
| Production | Run the service | Real personal data | `Deny` | CI only | Not applicable |

- **Same templates, different configuration.** Each environment has its own [configuration file](../infra/README.md#the-configuration-contract) and subscription; the Bicep or Terraform code is identical. The examples in this repository show only production (`musterbank.json`, `musterfirma.json`); the sandbox and test files above are a naming suggestion.
- **No real personal data outside production.** Masked or pseudonymised data is still personal data under GDPR (Recital 26), so testing with it needs its own lawful basis and safeguards. Synthetic or truly anonymised data avoids the question.
- **Promote the artefact, not a rebuild.** The agent version that passed testing is the one deployed to production, identified by its Git commit.
- **Built today:** the templates and one configuration per entity. The environments, the test stage, its tests, the release gate and the CI-only deployment are planned.

## 12. Incident response

From detection to report, for an incident involving an agent. The process extends the organisation's existing incident process; it does not replace it.

```mermaid
flowchart TB
    subgraph DET["1 Detect"]
        D1["Azure Monitor alerts"]
        D2["Drift check"]
        D3["Override-rate spike"]
        D4["Staff or customer report"]
    end

    TRI["2 Triage<br>on-call, severity, incident owner"]

    subgraph CON["3 Contain"]
        K1["Stop calls: client app off,<br>remove its Agent Consumer role"]
        K2["Stop tool use: block the<br>agent identity at the gateway"]
        K3["Roll back: point to the<br>previous agent version"]
    end

    subgraph CLS["4 Classify and report, alongside containment"]
        R1["GDPR personal-data breach<br>authority within 72 hours"]
        R2["DORA major ICT incident<br>4 h after classification, max 24 h<br>after awareness; then 72 h, 1 month"]
        R3["AI Act serious incident<br>15 days; 2 days widespread or<br>critical infrastructure; 10 days death"]
        R4["NIS2 significant incident,<br>where NIS2 measures apply"]
    end

    REC["5 Recover<br>redeploy, restore, resume"]
    PIR["6 Review<br>root cause; update controls,<br>manifests, tests and alerts"]

    DET --> TRI
    TRI --> CON
    TRI -->|"clocks start at awareness"| CLS
    CON --> REC
    CLS --> REC
    REC --> PIR

    classDef planned stroke-dasharray: 5 5
    class D1,D2,D3,D4,TRI,K1,K2,K3,R1,R2,R3,R4,REC,PIR planned
```

| Step | What happens | Control |
| --- | --- | --- |
| Detect | Alerts on the platform logs; the drift check finds unapproved changes; a rising override rate shows the agent is going wrong; people report problems | C-LOG-01, C-REG-01, C-HO-01 |
| Contain | Stop the agent in the quickest way that works, and check that it worked. Foundry has no switch to disable an agent yet, so use the options together: the client application stops calling the agent and loses its *Foundry Agent Consumer* role (role changes can take minutes, and do not stop callers with other roles or other authorisation schemes); the gateway refuses the agent's tool calls (this stops actions, not answers); or the agent is pointed back to its previous version (open conversations may keep the old version until they go idle). A deployer of a high-risk agent that believes it presents a risk informs the provider or distributor and the market surveillance authority, and suspends use (AI Act Art. 26(5)) | C-INC-01, C-DEP-01 |
| Classify and report | One incident can trigger several reports with different clocks, and the clocks start when the organisation becomes aware, not when containment ends. The incident owner checks each regime straight away, alongside containment | C-INC-01, C-FS-02 |
| Recover | Redeploy or restore as in [view 10](#10-resilience-and-exit) | C-FS-04 |
| Review | Root cause; update the controls, the agent manifest and the tests so it cannot recur | C-TST-01, C-REG-01 |

**Reporting clocks** (check the current rules and your authority's procedures; this is not legal advice):

- **GDPR:** a personal-data breach goes to the supervisory authority without undue delay and, where feasible, within 72 hours of becoming aware, unless it is unlikely to result in a risk; affected people are told without undue delay if the risk is high (Arts. 33–34).
- **DORA (financial entities):** for a major ICT-related incident, the initial notification is due within 4 hours of classifying it as major and no later than 24 hours after becoming aware; the intermediate report within 72 hours of the initial notification; the final report within one month of the intermediate report. Credit institutions get no weekend or holiday extension for the initial notification and intermediate report ([Delegated Regulation (EU) 2025/301, Art. 5](https://eur-lex.europa.eu/eli/reg_del/2025/301/oj)).
- **AI Act (Annex III high-risk agents, from 2 December 2027):** the provider reports a serious incident to the market surveillance authority immediately once it establishes a causal link or its reasonable likelihood, and no later than 15 days after becoming aware; 2 days for a widespread infringement or a serious and irreversible disruption of critical infrastructure; 10 days in the event of a death (Art. 73). For Annex III systems whose providers already have equivalent EU reporting duties (arguably a bank under DORA), only infringements of EU-law obligations that protect fundamental rights are reported under the AI Act (Art. 73(9), with Art. 3(49)(c)).
- **NIS2, where its measures apply:** an early warning within 24 hours, an incident notification within 72 hours, and a final report within one month (Art. 23). For banks, DORA applies instead.

**Built today:** the platform logs and the change history that detection and investigation rely on. Alert rules, the drift check, override-rate reporting and the containment runbook are planned.

## Sources

The diagrams summarise the sources cited in the [architecture](03-architecture.md#sources), the [threat model](04-threat-model.md), the [control matrix](05-control-matrix.md) and the [infrastructure guide](../infra/README.md#sources). Checked on 2026-11-23 against Microsoft Learn and EUR-Lex: the disaster-recovery pages linked under view 10, Delegated Regulation (EU) 2025/301 for view 12, the network paths in view 4 (pages linked under that view), [guardrail intervention points](https://learn.microsoft.com/azure/foundry/guardrails/intervention-points) for view 7, and [Foundry RBAC](https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry) for view 6.
