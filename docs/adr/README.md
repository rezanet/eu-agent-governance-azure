<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Architecture decision records

> **Every decision has a price. These records say what it was.**

Each record explains one significant decision: the context, the options considered, what was decided, and the consequences, including the downsides. Adopters should re-make these decisions for their own context; the records show what to weigh.

| ADR | Decision | Status |
| --- | --- | --- |
| [0001](0001-model-access-path.md) | Model access: Foundry guardrails for agents by default; AI gateway for other model traffic and tools | Accepted |
| [0002](0002-per-agent-identity.md) | One Entra agent identity per agent, least privilege | Accepted |
| [0003](0003-provider-deployer-role.md) | Treat every in-house agent as AI Act provider and deployer by default | Accepted |
| [0004](0004-region-and-data-zone.md) | EU Data Zone model deployments; region chosen by service availability | Accepted |
| [0005](0005-infrastructure-as-code.md) | Bicep and Terraform from one configuration file, built on the Foundry pattern modules; both tool controls | Accepted |

Format: a short version of [MADR](https://adr.github.io/madr/). A superseded record is kept and marked, not deleted.
