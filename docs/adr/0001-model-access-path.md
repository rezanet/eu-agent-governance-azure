<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# ADR-0001: Model-access path for agents

- **Status:** Accepted
- **Date:** 2026-11-23
- **Layer:** 4 (Model access)

## Context

An organisation governing AI centrally often wants every model call to pass through an **AI gateway** (Azure API Management or Azure AI Gateway) for token limits, per-consumer metrics, logging and a single policy point.

For Foundry agents this is not free:

- By default, a Foundry agent calls model deployments in its own project, and **Foundry guardrails** apply: Prompt Shields for user-prompt and document attacks, harmful-content filters, and controls at the user-input, tool-call, tool-response and output intervention points.
- To route an agent's model calls through a gateway, the model must be added as a **connected model** ("bring your own model"). Foundry **guardrails do not support connected models** ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/how-to/ai-gateway#review-supported-configurations-and-limitations)). Content safety must then be rebuilt in the gateway, for example with API Management's content-safety policy ([Microsoft Learn](https://learn.microsoft.com/azure/api-management/api-management-policies#ai-gateway)).
- Private networking for the gateway path needs a specific, validated topology.

## Options

| | A. Foundry guardrails (direct) | B. AI gateway (connected model) |
| --- | --- | --- |
| Prompt Shields incl. document attacks | Yes, native | Must be configured in the gateway |
| Tool-call and tool-response controls | Yes, for supported tools | No |
| Central token limits and chargeback | Per deployment only | Yes, per consumer |
| One policy point across many apps and agents | No | Yes |
| Networking complexity | Lower | Higher |
| Explainability to an auditor | Simple | More moving parts |

## Decision

**Option A for agents.** Each agent's model calls go to deployments in its own Foundry project, governed by Foundry guardrails with document-attack detection enabled.

**The AI gateway is still used**, but for what it does best:

- model calls from **non-agent applications**;
- fronting **MCP tool servers** for authentication, per-agent authorisation, content safety on tool requests and responses, rate limits and logging;
- **token metrics and limits** where they are needed across applications.

Revisit this decision when Foundry guardrails support connected models, or when an organisation must route all model traffic through one gateway; then take option B and move content safety into the gateway.

## Consequences

- **Good:** agents keep the strongest built-in protections, including tool-response scanning for supported tools. Fewer components to explain and to fail.
- **Bad:** token limits for agents are set per deployment, not per consumer. Cost reporting for agents relies on Foundry and Azure Monitor metrics, not on the gateway.
- **Gap, closed by the gateway:** guardrail tool controls do not cover MCP servers today. MCP tools are therefore fronted by API Management with its content-safety policy on tool requests and responses ([Microsoft Learn](https://learn.microsoft.com/azure/api-management/llm-content-safety-policy)), plus allow-listing and approval (layer 5). API Management's MCP features are not available in workspaces, so use a dedicated instance or the service-level configuration.

## Sources

Checked 2026-11-23: [Bring your own model to Foundry Agent Service](https://learn.microsoft.com/azure/foundry/agents/how-to/ai-gateway); [Guardrails overview](https://learn.microsoft.com/azure/foundry/guardrails/guardrails-overview); [Intervention points](https://learn.microsoft.com/azure/foundry/guardrails/intervention-points); [AI gateway in API Management](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities).
