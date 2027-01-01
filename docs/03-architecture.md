<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# 3. Reference architecture

> **Keep safety controls where the platform enforces them natively, and put the gateway where it adds the most: in front of the tools.**
>
> **Service as-of date: 23 November 2026.** Azure AI services change quickly; features marked *preview* may change or be withdrawn. Each claim links to Microsoft Learn. Not affiliated with Microsoft.

For diagrams of the whole solution from twelve viewpoints (high-level design, application, infrastructure, traffic flow, data flow, identity, security, change control, governance, resilience, environments, incident response), see [Architecture views](06-architecture-views.md).

Seven control layers govern every agent. Six sit around the agent's request path; the seventh, **platform policy**, is the boundary that contains them all. Every layer writes to the **evidence** store, so each control can be proven after the fact.

## The seven layers

```mermaid
flowchart TB
    subgraph POL["3 · Platform policy — Azure Policy across the EU landing zone"]
        direction TB
        subgraph GOV["Governance plane"]
            ID["1 · Identity<br>Entra Agent ID per agent"]
            REG["2 · Registry and classification<br>Agent manifest in Git, checked in CI<br>Agent inventory"]
        end
        REQ["Request<br>staff or channel"] --> AG["Agent<br>Foundry prompt agent"]
        AG --> MA["4 · Model access<br>Foundry guardrails (ADR-0001)"]
        MA --> MOD["Model<br>EU Data Zone deployment (ADR-0004)"]
        AG -->|tool calls| TL["5 · Tools and egress<br>MCP tools behind API Management,<br>approval, controlled outbound network"]
        AG -->|high-risk actions| HO["6 · Human oversight<br>named approver in the client app"]
        ID -.-> AG
        REG -.-> AG
        EV["7 · Evidence<br>traces, sign-in logs, gateway logs,<br>policy state, immutable store, evidence report"]
        AG -.->|logs| EV
        MA -.->|logs| EV
        TL -.->|logs| EV
        HO -.->|records| EV
    end
```

| Layer | Question it answers | Main Azure service or repo artefact |
| --- | --- | --- |
| 1. Identity | Which agent acted, and what could it touch? | Microsoft Entra Agent ID; Azure RBAC |
| 2. Registry and classification | Which agents exist, who owns them, what is their risk class and AI Act role, and has anything changed without review? | Agent manifest and `agentgov check` (this repo); Entra agent inventory; Microsoft Agent 365 |
| 3. Platform policy | Can anything be deployed outside the rules? | Azure Policy initiative |
| 4. Model access | Are model calls filtered, limited and attributable? | Foundry guardrails |
| 5. Tools and egress | Can the agent call only what it should, and reach only where it should? | MCP tools with approval; Azure API Management in front of tools; bring-your-own virtual network; Azure Firewall |
| 6. Human oversight | Does a named person really decide before a high-risk outcome? | Approval step in the client application |
| 7. Evidence | Can we prove all of this afterwards? | Application Insights, Log Analytics, Entra logs, immutable Blob Storage, `agentgov report` |

## Scope of the reference design

- **Agent type: prompt agents.** Foundry offers *prompt agents*, configured declaratively and run on Microsoft-managed compute, and *hosted agents*, which run your own code ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive#key-concepts)). Version 0.1 uses prompt agents: they are simpler to govern and to explain. Hosted agents are an extension point.
- **One Foundry project per high-risk agent.** A project is the boundary for connections, the project managed identity and data. Giving each high-risk agent its own project keeps its tools and data apart from other agents. Low-risk agents can share a project.
- **What projects do not separate.** All projects in a Foundry account share the account's delegated subnet, so **network egress is controlled per account, not per agent**. Each project also consumes addresses in that subnet; Microsoft estimates roughly 250 projects per account at low traffic and as few as 25 under heavy traffic ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive#subnet-sizing-and-ip-allocation)). Size the subnet with headroom.
- **Region and data zone** are fixed by [ADR-0004](adr/0004-region-and-data-zone.md).

## Layer 1: Identity

Each agent created with the current Foundry agent model gets its **own Microsoft Entra agent identity**, a special service principal created under an *agent blueprint*. A new agent identity starts **without downstream resource permissions**; access is granted explicitly with Azure RBAC ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity)).

**Which identity a tool call uses depends on the tool type:**

| Tool type | Identity used to reach the downstream resource |
| --- | --- |
| MCP server, Agent2Agent (A2A) | The **agent's own identity** (when configured for agent-identity authentication), or the project managed identity, a key, or on-behalf-of the user |
| OpenAPI | The **project managed identity** (shared by every agent in the project), a key, or none ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/openapi#authenticate-by-using-managed-identity-microsoft-entra-id)) |

So per-agent least privilege only holds for tools that authenticate with the agent's identity. Design rules:

- Use the current agent model so each agent has its own identity ([ADR-0002](adr/0002-per-agent-identity.md)).
- Expose business systems to agents as **MCP tools using agent-identity authentication**. Where an OpenAPI tool is unavoidable, the **project** is the permission boundary, which is one more reason for one project per high-risk agent.
- Grant the least-privileged role at the narrowest scope. An agent can still call models in its own project without a separate grant.
- Give every agent identity a named **owner** and **sponsor**, and apply Conditional Access, access reviews and expiry through Microsoft Entra.
- Keep secrets out of prompts and code. Credentials live on project connections, backed by **Azure Key Vault** where a key is unavoidable.

**Evidence:** Entra sign-in and audit logs record which agent identity obtained a token for which resource, and Foundry tracing records each tool call per agent ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity#monitor-and-audit-agent-identity-activity)).

## Layer 2: Registry, classification and change control

**Three records, reconciled:**

- **The agent manifest (this repo):** the design-time record. A YAML file per agent records its owner, purpose, risk class, AI Act role, data categories, permitted tools and claimed controls. `agentgov check` runs in CI and blocks an agent whose manifest is incomplete or inconsistent with its risk class.
- **The Entra agent inventory:** every agent created with the current model gets an Entra agent identity, so the tenant's list of agent identities shows what actually exists in Foundry ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity#identity-management-and-governance)). Reconciling it against the manifests finds unregistered ("shadow") agents.
- **Microsoft Agent 365 (optional):** Microsoft's enterprise control plane, whose registry covers agents across Foundry, Copilot Studio and other sources ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-365-integration)). It syncs **published** Foundry agents, so it does not replace the identity inventory. Viewing the inventory needs only an admin role; governance and security features need Agent 365 licences, which are per user. Check the [Agent 365 service description](https://learn.microsoft.com/office365/servicedescriptions/microsoft-agent-365/microsoft-agent-365) before relying on it.

**Change control.** A manifest in Git means nothing if anyone with project access can change the deployed agent. So:

- only the CI deployment identity may create or modify agents in governed projects; people get read access through a custom role, because the built-in Foundry User role includes permission to write agents;
- CI deploys the agent definition from the repository after `agentgov check` passes;
- a scheduled check compares the deployed agent definition with the repository and raises an incident on drift.

The risk class comes from the [classification guide](02-risk-classification.md).

## Layer 3: Platform policy

Azure Policy enforces the rules that no single team should be able to switch off:

- no public network access on AI, storage and key-management resources;
- resources only in approved EU regions;
- model deployments only of the approved data-zone type ([ADR-0004](adr/0004-region-and-data-zone.md));
- agents and toolboxes saved only with approved tools, which blocks tools that reach public endpoints (for example web search) unless approved, using the built-in policy *Microsoft Foundry agents and toolboxes should only use approved tools* (preview) ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/control-plane/govern-tools#assign-an-azure-policy-for-tools));
- model deployments only of approved models, and no preview models.

The policies are in [`infra/`](../infra/README.md): a platform initiative assigned to the subscription, and the tool and model policies assigned at the Foundry account. Only the deployment-type rule needs a custom definition; the others are built-in.

## Layer 4: Model access

Agents call model deployments in their own Foundry project, governed by **Foundry guardrails**. Guardrails apply controls at four intervention points: user input, tool call, tool response and output ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/guardrails/guardrails-overview)). Turn on **Prompt Shields** for both user prompt attacks and **document attacks**; document-attack detection is off by default ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/openai/concepts/content-filter-prompt-shields)). The tool-call and tool-response intervention points are in preview.

Routing agent model calls through an AI gateway instead is possible, but Foundry guardrails do not support such *connected models*. [ADR-0001](adr/0001-model-access-path.md) explains the choice.

**Supporting controls:**

- **Pin model versions** and disable automatic upgrades for governed deployments, so a model change goes through the same review as a code change.
- **Set quota and rate limits** per deployment, as a cost and denial-of-service control.

**Known limit:** guardrail controls at the tool-call and tool-response points work only for tools that support moderation: Foundry IQ (Azure AI Search), Azure Functions, OpenAPI, SharePoint, Fabric Data Agent, Bing grounding, Bing Custom Search and Browser Automation. MCP servers are not covered ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/guardrails/intervention-points#supported-tools)). Layer 5 compensates.

## Layer 5: Tools and egress

Tools are where an agent can **do** things, so they get the most control.

**Choose the tool type deliberately.** Each tool type gives a different combination of controls:

| | MCP tool | OpenAPI tool | Azure Functions tool |
| --- | --- | --- | --- |
| Per-agent identity | Yes (agent-identity authentication) | No (project managed identity) | Not via agent identity |
| Approval gate | Yes (`require_approval`) | No | No |
| Guardrail tool-response scan | No: use the gateway (below) | Yes | Yes |

The reference design uses **MCP tools fronted by Azure API Management** for business systems. That combines per-agent identity, approval, and content safety on tool traffic in the gateway.

**Keep per-agent identity through the gateway.** Behind API Management, the MCP server sees the gateway's identity, not the agent's. So the gateway must carry the agent's least privilege: it validates the agent-identity token (for example with the `validate-azure-ad-token` policy), allows only known agent identities, and authorises each tool per agent. The backend MCP server accepts calls only from API Management.

**Allow-list.** Each agent's manifest lists its tools. For MCP tools, set `allowed_tools` to a **non-empty** list: an empty list allows every tool the server exposes ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/model-context-protocol#best-practices)). Two platform controls back this up ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/control-plane/govern-tools)):

- **When an agent is saved:** Azure Policy rejects agent and toolbox definitions with unapproved tool types or MCP endpoints (layer 3).
- **When an agent runs:** each project's `toolControls` property, set to deny by default, allows only the listed tools, even for agent versions saved earlier.

Both are in preview, and neither inspects hosted-agent code. The two lists must match; the [infrastructure check](../infra/README.md#two-layers-of-tool-control) enforces that.

**Approval.** For prompt agents, an MCP tool with `require_approval: always` (the default) pauses the run and returns an `mcp_approval_request`; the tool runs only after the caller sends an `mcp_approval_response` with approval ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/model-context-protocol#set-up-the-mcp-connection)). Foundry cannot tell whether a person or code approved, so the **client application** must put a named human in that step and log the decision. OpenAPI and Azure Functions tools have no approval gate: consequential actions must be exposed only through MCP tools with approval, or the tool must have no write capability. (For toolboxes used by hosted agents, the endpoint does not block the call at all; the runtime must enforce approval.)

**Content safety on tool traffic.** Because guardrails do not scan MCP tool responses, API Management in front of the MCP server applies a content-safety policy to tool requests and responses ([Microsoft Learn](https://learn.microsoft.com/azure/api-management/llm-content-safety-policy)), plus authentication, rate limits and logging. Treat every tool description and result from a remote MCP server as untrusted input.

**Network egress.**

- The Foundry account uses **private networking with a bring-your-own virtual network**: a delegated subnet for agent traffic and a private endpoint for inbound access ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options)).
- Tool calls to your network (MCP, OpenAPI, Azure Functions, A2A) go through a **single-tenant data proxy** in the delegated subnet, then through an **Azure Firewall** in a hub virtual network with an FQDN allow-list ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive#how-traffic-flows); [Microsoft Learn](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link#hub-and-spoke-and-firewall-network-configuration)).
- **Not everything passes your firewall.** Code Interpreter and function calling run on Microsoft's backbone; Bing, web search and SharePoint grounding use public endpoints ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link#set-up-walkthrough-for-outbound-network-isolation)). Control these with the tool allow-list and Azure Policy, not the firewall.
- **Decide this at the start.** Outbound network settings cannot be changed on an existing Foundry deployment; adding them later means redeploying ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link#limitations-and-considerations)).

## Layer 6: Human oversight

For high-risk agents, the classification guide explains what makes oversight **meaningful**. Architecturally:

- The agent prepares; a person decides. The agent holds no tool that can complete the high-risk action on its own.
- The client application identifies the **named reviewer**, shows them the **source documents** as well as the agent's summary, and records every approval and **override** with who, when and what changed.
- Override rates are reported, to detect rubber-stamping.

Agent A, which is not high-risk, follows the same pattern because a human sends every reply. The difference is in how much evidence is kept.

## Layer 7: Evidence

| Evidence | Source | Retention driver |
| --- | --- | --- |
| Agent traces and tool calls | Foundry tracing in Application Insights | Risk class (manifest) |
| Agent sign-ins and identity changes | Microsoft Entra sign-in and audit logs | Security policy |
| Tool-gateway logs | API Management logging to Azure Monitor | Risk class |
| Approval and override records | Client application, written to Log Analytics | High-risk: at least six months (AI Act Art. 26(6)) |
| Agent-definition changes and drift alerts | CI pipeline and drift check | Audit cycle |
| Policy compliance state | Azure Policy | Audit cycle |
| Periodic evidence packs | `agentgov report`, exported to Blob Storage with an immutability policy | Audit cycle |

**Logging level follows risk class.** Recording full prompts and outputs helps traceability but collects personal data. The manifest sets the level per agent: metadata only for low-risk agents, content logging with restricted access for high-risk agents where traceability requires it.

## Supporting services

These are not layers of their own, but the design depends on them:

- **Agent state stores.** In Foundry's standard setup, conversations, files and vector stores are kept in **your own** Azure Cosmos DB, Storage and AI Search resources ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/environment-setup#set-up-your-agent-environment)). They hold personal data, so they need GDPR retention and erasure rules, sit in the same EU region, and are covered by the platform policy.
- **Azure Key Vault** for any connection secret that cannot be replaced by an identity.
- **Microsoft Defender** and **Microsoft Purview** as security-operations integrations. Since 1 July 2026, agent-level discovery, posture and threat protection for Foundry agents need a Microsoft Agent 365 licence; Defender for Cloud still discovers Foundry accounts and projects ([Microsoft Learn](https://learn.microsoft.com/defender-xdr/security-for-ai/transition-agent-security-to-agent-365)). Evaluate them for your licensing and risk; v0.1 does not configure them.

## Request flow: Agent C (credit pre-screening)

```mermaid
sequenceDiagram
    autonumber
    actor Officer as Credit officer
    participant App as Client application
    participant Agent as Foundry prompt agent<br>(own Entra Agent ID)
    participant Guard as Foundry guardrails
    participant Model as Model<br>(EU Data Zone)
    participant APIM as API Management<br>(content safety, logs)
    participant Tool as Document MCP server<br>(read only)
    participant Evidence as Evidence store

    Officer->>App: Open application file
    App->>Agent: Summarise applicant documents
    Agent->>Guard: Prompt (input checks)
    Guard->>Model: Allowed prompt
    Model-->>Agent: Plan: call read_application_file
    Agent->>APIM: MCP call with agent identity token
    APIM->>APIM: Validate token, check agent may use this tool
    APIM->>Tool: Allowed request (gateway identity)
    Tool-->>APIM: Documents
    APIM-->>Agent: Documents after content-safety check
    Agent->>Guard: Documents and instructions (input checks)
    Guard->>Model: Allowed content
    Model-->>Guard: Summary and flags
    Guard-->>Agent: Output checks passed
    Agent-->>App: Summary, flags, links to sources
    App->>Officer: Summary beside the source documents
    Officer->>App: Decision, with override if they disagree
    App->>Evidence: Named approval or override record
    Agent-->>Evidence: Traces (identity, tools, guardrail results)
```

The read-only document tool needs no approval gate. The agent never takes the credit decision, and it cannot: no tool it holds can approve or reject an application.

## What this design does not cover

- **Hosted agents.** They add network egress controls in guardrails and their own sandboxed compute; see Microsoft's guidance before adopting them.
- **Multi-agent systems and agent-to-agent calls.** The same layers apply, but trust between agents needs its own design.
- **A test harness.** Version 0.1 requires robustness and tool-misuse testing as a control; it does not ship the tests.

## Sources

Checked on 23 November 2026, Microsoft Learn unless stated:

- [Agent identity concepts in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity)
- [Connect agents to OpenAPI tools](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/openapi)
- [Connect agents to Model Context Protocol servers](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/model-context-protocol)
- [Create and manage a toolbox (tool approval)](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/toolbox)
- [Microsoft Agent 365 integration with Foundry](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-365-integration) and [Agent 365 overview](https://learn.microsoft.com/microsoft-agent-365/overview)
- [Guardrails and controls overview](https://learn.microsoft.com/azure/foundry/guardrails/guardrails-overview) and [intervention points](https://learn.microsoft.com/azure/foundry/guardrails/intervention-points)
- [Prompt Shields](https://learn.microsoft.com/azure/foundry/openai/concepts/content-filter-prompt-shields)
- [Bring your own model to Foundry Agent Service](https://learn.microsoft.com/azure/foundry/agents/how-to/ai-gateway)
- [AI gateway in Azure API Management](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities) and [content-safety policy](https://learn.microsoft.com/azure/api-management/llm-content-safety-policy)
- [Networking options for Foundry Agent Service](https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options) and [networking deep dive](https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive)
- [Configure network isolation for Microsoft Foundry](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link)
- [Set up your agent environment](https://learn.microsoft.com/azure/foundry/agents/environment-setup)
- [Deployment types for Foundry Models](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types)
