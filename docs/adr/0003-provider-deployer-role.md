<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# ADR-0003: Treat in-house agents as AI Act provider and deployer

- **Status:** Accepted
- **Date:** 2026-11-23
- **Layers:** 2 (Registry and classification), 7 (Evidence)

## Context

Under the AI Act, the entity that develops an AI system and puts it into service under its own name is its **provider**; the entity that uses it is its **deployer** (Art. 3(3) and (4)). For a high-risk system, most obligations fall on the provider: risk management, data governance, technical documentation, logging capability, quality management, conformity assessment, registration and post-market monitoring. See the [classification guide](../02-risk-classification.md#step-5-what-is-our-role).

Organisations building agents on a cloud platform often assume the platform vendor is the provider and they are "only a user". For an agent they built themselves, that is usually wrong: the vendor provides the model and platform, not the agent.

## Options

1. Decide the role case by case, with no default.
2. **Default to "provider and deployer"** for every agent built in-house; allow "deployer only" with a documented justification.
3. Default to "deployer only".

## Decision

**Option 2.** Every agent's manifest records its AI Act role. The default for an agent built in-house is **provider and deployer**, assessed per **legal entity**. "Deployer only" needs a documented justification, for example that another group company built the agent; record it in the classification reasoning that the manifest's `classification.basis` points to.

The architecture is designed so that the provider duties can be met:

- **logging capability** is designed into the platform (layer 7) rather than added per agent; platform logs are deployed by the infrastructure code, and tracing of agent runs is still planned;
- **human oversight** is part of the design (layer 6), not left to the deployer;
- **documentation** (risk management, instructions for use, technical documentation) should be referenced from the manifest's control evidence; `agentgov check` requires a status and evidence line for each provider control (C-PRV-01), but it does not yet check the documents themselves.

## Consequences

- **Good:** high-risk agents cannot slip into production with deployer-only paperwork. The design generates provider evidence from the start.
- **Bad:** more documentation work for high-risk agents. Some organisations will find the default heavier than their legal assessment requires; they can override it with a justification.
- **Financial services:** a financial institution that is itself the provider can meet parts of the quality-management and record-keeping duties through existing governance (Arts. 17(4), 18(3), 19(2)). That relief does not apply if a non-financial group company is the provider.

## Sources

Regulation (EU) 2024/1689 as amended by Regulation (EU) 2026/1744, Arts. 3, 16–19, 25, 26: [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj). Checked 2026-11-23.
