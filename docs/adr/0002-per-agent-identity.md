<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# ADR-0002: One identity per agent

- **Status:** Accepted
- **Date:** 2026-11-23
- **Layer:** 1 (Identity)

## Context

When an agent calls a tool, something must authenticate to the tool's resource. Foundry supports:

- a **shared project identity** used by legacy agents in a project; and
- a **unique Microsoft Entra agent identity per agent**, created under an agent blueprint, for agents built with the current agent model ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity#identity-management-and-governance)).

A shared identity means every agent in the project has the union of all their permissions, and logs cannot tell which agent acted.

## Options

1. Shared project identity.
2. Per-agent identity, permissions granted per agent.
3. Per-agent identity, plus user-delegated (on-behalf-of) access where the agent acts for a specific person. This is in preview.

## Decision

**Option 2 by default; option 3 where an agent acts on a named user's data and the tool supports it.**

- Every agent is created with the current agent model, so it gets its own identity. A legacy agent is either recreated or moved with Microsoft's documented upgrade path; either way its identity changes.
- Each identity gets the least-privileged role at the narrowest scope on each tool resource, recorded in the access-review records; the manifest records the tools the agent may call.
- Each identity has a named owner and sponsor in Microsoft Entra, with access reviews and expiry.

## Consequences

- **Good:** permissions match each agent's purpose (OWASP ASI03). Entra sign-in logs and Foundry traces attribute every action to one agent. Conditional Access and identity protection apply per agent.
- **Bad:** more identities and role assignments to manage. Migrating a legacy agent changes its identity, and existing role assignments do not carry over.
- **Identity depends on the tool type.** Per-agent identity applies only to tools that support agent-identity authentication: MCP and A2A tools, and delegated targets. OpenAPI tools use the **project managed identity**, so for those the project, not the agent, is the permission boundary ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/openapi#authenticate-by-using-managed-identity-microsoft-entra-id)). The reference design therefore exposes business systems as MCP tools.
- **Note:** an agent can still call models in its own project without a separate grant. Isolation between agents of different risk classes therefore also relies on **separate projects** (see the [architecture](../03-architecture.md#scope-of-the-reference-design)).

## Sources

Checked 2026-11-23: [Agent identity concepts in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-identity); [Use Microsoft Entra Agent ID with Microsoft Foundry](https://learn.microsoft.com/entra/agent-id/integrate-microsoft-foundry-agent).
