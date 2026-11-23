<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# 3. Reference architecture

> **Service as-of date: 23 November 2026.** Azure AI services change quickly; features marked *preview* may change or be withdrawn. Each claim links to Microsoft Learn. Not affiliated with Microsoft.

Seven control layers govern every agent. Six sit around the agent's request path; the seventh, **platform policy**, is the boundary that contains them all. Every layer writes to the **evidence** store, so each control can be proven after the fact.

## The seven layers

```mermaid
flowchart TB
    subgraph POL["3 · Platform policy — Azure Policy across the EU landing zone"]
        direction TB
        subgraph GOV["Governance plane"]
            ID["1 · Identity<br>Entra Agent ID per agent"]
            REG["2 · Registry and classification<br>Agent manifest in Git, checked in CI<br>Agent 365 inventory"]
        end
        REQ["Request<br>staff or channel"] --> AG["Agent<br>Foundry prompt agent"]
        AG --> MA["4 · Model access<br>Foundry guardrails, or AI gateway (ADR-0001)"]
        MA --> MOD["Model<br>EU Data Zone deployment (ADR-0004)"]
        AG -->|tool calls| TL["5 · Tools and egress<br>allow-listed tools, approval,<br>controlled outbound network"]
        AG -->|high-risk actions| HO["6 · Human oversight<br>meaningful review in the client app"]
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
| 2. Registry and classification | Which agents exist, who owns them, what is their risk class and AI Act role? | Agent manifest and `agentgov check` (this repo); Microsoft Agent 365 |
| 3. Platform policy | Can anything be deployed outside the rules? | Azure Policy initiative |
| 4. Model access | Are model calls filtered, limited and attributable? | Foundry guardrails; Azure API Management as AI gateway |
| 5. Tools and egress | Can the agent call only what it should, and reach only where it should? | Tool allow-lists and approval; bring-your-own virtual network; Azure Firewall |
| 6. Human oversight | Does a person really decide before a high-risk outcome? | Approval step in the client application |
| 7. Evidence | Can we prove all of this afterwards? | Application Insights, Log Analytics, Entra logs, immutable Blob Storage, `agentgov report` |

## Scope of the reference design

- **Agent type: prompt agents.** Foundry offers *prompt agents*, configured declaratively and run on Microsoft-managed compute, and *hosted agents*, which run your own code ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive#key-concepts)). Version 0.1 uses prompt agents: they are simpler to govern and to explain. Hosted agents are an extension point; where they differ, this document says so.
- **One Foundry account, one project per agent.** A project is the natural boundary for permissions, connections and network resources. Separate projects keep a high-risk agent's tools and data apart from a low-risk one's.
- **Region and data zone** are fixed by [ADR-0004](adr/0004-region-and-data-zone.md).

## Layer 1: Identity

Each agent created with the current Foundry agent model gets its **own Microsoft Entra agent identity**, a special service principal created under an *agent blueprint*. A new agent identity starts **without downstream resource permissions**; access is granted explicitly with Azure RBAC ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity)).

Design rules:

- Use the current agent model so each agent has its own identity; do not rely on the legacy shared project identity ([ADR-0002](adr/0002-per-agent-identity.md)).
- Grant each agent the least-privileged role at the narrowest scope on each tool's resource. Note that an agent can still call models inside its own project without a separate grant.
- Give every agent identity a named **owner** and **sponsor**, and apply Conditional Access, access reviews and expiry through Microsoft Entra.
- Keep secrets out of prompts and code. Credentials for tools live on the project's connections, not in the agent.

**Evidence:** Entra sign-in and audit logs record which agent identity obtained a token for which resource, and Foundry tracing records each tool call per agent ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity#monitor-and-audit-agent-identity-activity)).

## Layer 2: Registry and classification

Two registries work together:

- **The agent manifest (this repo).** A YAML file per agent records its owner, purpose, risk class, AI Act role, data categories, permitted tools and claimed controls. `agentgov check` runs in CI and blocks an agent whose manifest is incomplete or inconsistent with its risk class. This works for any organisation, with or without Microsoft 365.
- **Microsoft Agent 365**, Microsoft's enterprise control plane for agents. Its registry inventories agents across Foundry, Copilot Studio and other sources, including agents discovered in the tenant, and tracks ownership for attestation workflows ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-365-integration)). Agent 365 is licensed separately; this repo documents the integration rather than automating it.

The manifest is the **design-time** record: what the agent is meant to be. Agent 365 is the **run-time** inventory: what actually exists. Reconciling the two catches unregistered ("shadow") agents.

The risk class comes from the [classification guide](02-risk-classification.md).

## Layer 3: Platform policy

Azure Policy enforces the rules that no single team should be able to switch off:

- no public network access on AI, storage and key-management resources;
- resources only in approved EU regions;
- model deployments only of the approved data-zone type ([ADR-0004](adr/0004-region-and-data-zone.md));
- tools that reach public endpoints (for example web-search grounding) blocked unless explicitly approved; Microsoft documents using Azure Policy for this ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link#set-up-walkthrough-for-outbound-network-isolation)).

Policy definitions ship in this repo from Phase 5 of the [roadmap](../README.md#roadmap). Where a built-in policy does not exist, a custom one is provided, and its effect (deny or audit) is stated.

## Layer 4: Model access

There are two ways an agent's model calls can be governed, and they are **mutually exclusive for a given model connection**:

1. **Foundry guardrails (default in this design).** The agent calls model deployments in its own project. Guardrails apply controls at four intervention points: user input, tool call, tool response and output ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/guardrails/guardrails-overview)). Turn on **Prompt Shields** for both user prompt attacks and **document attacks**; document-attack detection is off by default ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/openai/concepts/content-filter-prompt-shields)).
2. **AI gateway.** The model sits behind Azure API Management (or the newer Azure AI Gateway) and the agent reaches it as a *connected model*. The gateway adds central token limits, per-consumer metrics and logging. But Foundry **guardrails do not support connected models**, so content safety must then be enforced in the gateway instead ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/how-to/ai-gateway)).

[ADR-0001](adr/0001-model-access-path.md) records why this design defaults to option 1 for agents and uses the gateway for non-agent model traffic and for tools.

Known limit: guardrail controls at the tool-call and tool-response points work only for tools that support moderation, which currently excludes MCP servers ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/guardrails/intervention-points#supported-tools)). Layer 5 compensates.

## Layer 5: Tools and egress

Tools are where an agent can **do** things, so they get the most control.

**Allow-list and approval.**

- Each agent's manifest lists the tools it may use. The agent definition contains only those tools.
- Consequential tools are configured with `require_approval: always`. Foundry passes this setting to the caller but **does not block the call itself**: the agent runtime or client application must stop, show the proposed tool call to a person, and continue only after approval. A system-prompt instruction is not enforcement ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/toolbox#handle-tool-approval-requirements)).
- In this design the **client application** enforces approval and records who approved what, which also produces the human-oversight evidence for layer 6.

**Network egress.**

- The Foundry account uses **private networking with a bring-your-own virtual network**: agent traffic to your resources leaves through a subnet you delegate, and inbound access goes through a private endpoint ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options)).
- For prompt agents, all outbound connectivity, including tool calls, goes through a **single-tenant data proxy** in that delegated subnet ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive#how-traffic-flows)).
- An **Azure Firewall** in a hub virtual network inspects and restricts outbound traffic with an FQDN allow-list ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link#hub-and-spoke-and-firewall-network-configuration)).
- **Decide this at the start.** Outbound network settings cannot be changed on an existing Foundry deployment; adding them later means redeploying ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link#limitations-and-considerations)).
- Not everything passes your firewall: tools that run on Microsoft's backbone or use public endpoints are controlled by allow-listing and Azure Policy, not by the firewall. The control matrix records this limit.

**MCP servers** can be fronted by API Management for authentication, rate limits and logging, and registered for discovery and governance ([Microsoft Learn](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities#ai-gateway-in-microsoft-foundry-preview)).

## Layer 6: Human oversight

For high-risk agents, the classification guide explains what makes oversight **meaningful**. Architecturally:

- The agent prepares; a person decides. The agent has no tool that can complete the high-risk action on its own.
- The client application shows the reviewer the **source documents**, not only the agent's summary.
- Every approval and **override** is recorded with who, when and what changed. Override rates are reported, to detect rubber-stamping.

Agent A, which is not high-risk, still uses the same pattern because a human sends every reply. The difference is in how much evidence is retained.

## Layer 7: Evidence

| Evidence | Source | Retention driver |
| --- | --- | --- |
| Agent traces and tool calls | Foundry tracing in Application Insights | Risk class (manifest) |
| Agent sign-ins and identity changes | Microsoft Entra sign-in and audit logs | Security policy |
| Model call metrics and logs (gateway path) | API Management logging to Azure Monitor | Risk class |
| Approval and override records | Client application, written to Log Analytics | High-risk: at least six months (AI Act Art. 26(6)) |
| Policy compliance state | Azure Policy | Audit cycle |
| Periodic evidence packs | `agentgov report`, exported to Blob Storage with an immutability policy | Audit cycle |

**Logging level follows risk class.** Recording full prompts and outputs helps traceability but collects personal data. The manifest sets the level per agent: metadata only for low-risk agents, content logging with restricted access for high-risk agents where traceability requires it. This balances GDPR data minimisation against AI Act record-keeping.

## Request flow: Agent C (credit pre-screening)

```mermaid
sequenceDiagram
    autonumber
    actor Officer as Credit officer
    participant App as Client application
    participant Agent as Foundry prompt agent<br>(own Entra Agent ID)
    participant Guard as Foundry guardrails
    participant Model as Model<br>(EU Data Zone)
    participant Tool as Document tool<br>(via data proxy)
    participant Evidence as Evidence store

    Officer->>App: Open application file
    App->>Agent: Summarise applicant documents
    Agent->>Guard: Prompt (input checks)
    Guard->>Model: Allowed prompt
    Model-->>Agent: Plan: read application file
    Agent->>Tool: Read file (agent identity, least privilege)
    Tool-->>Agent: Documents
    Agent->>Guard: Documents (document-attack checks)
    Guard->>Model: Allowed content
    Model-->>Agent: Summary and flags
    Agent-->>App: Summary, flags, links to sources
    App->>Officer: Summary beside the source documents
    Officer->>App: Decision, with override if they disagree
    App->>Evidence: Approval or override record
    Agent-->>Evidence: Traces (identity, tools, guardrail results)
```

The agent never takes the credit decision. It cannot: no tool it holds can approve or reject an application.

## What this design does not cover

- **Hosted agents.** They add network egress controls in guardrails and their own sandboxed compute; see Microsoft's guidance before adopting them.
- **Multi-agent systems and agent-to-agent calls.** The same layers apply, but trust between agents needs its own design.
- **Model evaluation and red-teaming.** Version 0.1 requires robustness and tool-misuse testing as a control; it does not ship a test harness.

## Sources

Checked on 23 November 2026, Microsoft Learn unless stated:

- [Agent identity concepts in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity)
- [Microsoft Agent 365 integration with Foundry](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-365-integration)
- [Guardrails and controls overview](https://learn.microsoft.com/azure/foundry/guardrails/guardrails-overview) and [intervention points](https://learn.microsoft.com/azure/foundry/guardrails/intervention-points)
- [Prompt Shields](https://learn.microsoft.com/azure/foundry/openai/concepts/content-filter-prompt-shields)
- [Bring your own model to Foundry Agent Service](https://learn.microsoft.com/azure/foundry/agents/how-to/ai-gateway)
- [AI gateway in Azure API Management](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities)
- [Create and manage a toolbox (tool approval)](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/toolbox)
- [Networking options for Foundry Agent Service](https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options) and [networking deep dive](https://learn.microsoft.com/azure/foundry/agents/concepts/agents-networking-deep-dive)
- [Configure network isolation for Microsoft Foundry](https://learn.microsoft.com/azure/foundry/how-to/configure-private-link)
- [Deployment types for Foundry Models](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types)
