<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# ADR-0004: Region and data zone

- **Status:** Accepted
- **Date:** 2026-11-23
- **Layers:** 3 (Platform policy), 4 (Model access)

## Context

Two separate choices decide where data goes:

- **The Azure region** of the Foundry resource decides where data **at rest** is stored (its Azure geography).
- **The model deployment type** decides where prompts and responses are **processed** ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types#data-processing-locations)):
  - **Global** types: may be processed in any Azure region where the model is deployed.
  - **Data Zone** types (`DataZoneStandard`, `DataZoneProvisionedManaged`, and Data Zone batch): processed only within the data zone. The **EU Data Zone follows the Azure EU Data Boundary**, which can include EFTA countries such as Norway and Switzerland as well as EU member states.
  - **Standard (regional)** types: processed within the Azure geography of the deployment.

For EU organisations the deployment type matters more than the region: a Global deployment in an EU region can still be processed outside Europe.

## Options

| Option | Processing location | Trade-off |
| --- | --- | --- |
| Global Standard | Anywhere | Best model availability and quota; weakest residency story |
| **EU Data Zone Standard** | EU Data Boundary | Good availability and quota; residency within the EU Data Boundary |
| Standard (regional) | The deployment's geography, for example Germany | Strongest residency; fewer models and lower quota |

## Decision

- **Deployment type: EU Data Zone Standard** by default, enforced by Azure Policy (layer 3). Organisations whose rules require processing inside one country choose **Standard (regional)** instead, and accept the reduced model choice.
- **Region:** a parameter. The default is **Germany West Central** if Foundry Agent Service with bring-your-own virtual network and the chosen model with a Data Zone deployment are available there when the infrastructure is built (Phase 5 of the [roadmap](../../README.md#roadmap)); otherwise **Sweden Central**, with the reason recorded here. **Checked 2026-11-23 for Phase 5: both conditions hold**, so the examples use Germany West Central. Foundry Agent Service supports agents with a private virtual network there, and the example model (`gpt-5.4-mini`, version 2026-03-17) is offered as Data Zone Standard ([regions](https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions#supported-regions); [models](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability#data-zone-standard)).
- The Foundry resource, its virtual network and the agent's dependent resources are in the **same region**.

## Consequences

- **Good:** a clear, enforceable residency position that a data-protection officer can understand: stored in the chosen EU region, processed within the EU Data Boundary.
- **Bad:** new models usually arrive on Global deployments first, so the newest models may not be usable immediately.
- **Other data follows other rules.** Agent state (conversations, files, vector stores) lives in your own Cosmos DB, Storage and AI Search resources in the standard setup, so keep them in the same region. Microsoft Agent 365 data follows the location of your **Entra tenant**, not the Azure region, and its collection can be turned off per Foundry resource ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-365-integration)).
- **Instant access bypasses deployment types.** Foundry's instant access (preview) calls models without a deployment, so a deployment-type policy does not apply to it. It is not yet offered in EU regions. Keep it disabled in governed environments, with an account setting or Azure Policy, until it is available in EU regions and has been assessed ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/concepts/instant-models)).
- **Watch:** Microsoft can add regions to a data zone without prior notice. Record the data-zone definition date in the evidence pack, and recheck it in each review.

## Sources

Checked 2026-11-23: [Deployment types for Microsoft Foundry Models](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types); [Data, privacy, and security for Models sold by Azure](https://learn.microsoft.com/azure/foundry/responsible-ai/openai/data-privacy); [Azure EU Data Boundary](https://learn.microsoft.com/privacy/eudb/eu-data-boundary-learn).
