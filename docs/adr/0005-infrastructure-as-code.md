<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# ADR-0005: Infrastructure as code

- **Status:** Accepted
- **Date:** 2026-11-23
- **Layers:** 3 (Platform policy), 4 (Model access), 5 (Tools and egress), 7 (Evidence)

## Context

The design must be deployable by organisations that use Bicep and by those that use Terraform. Two parallel code bases drift apart easily: a region or a tool allowed in one and not the other is a governance gap that nobody notices. Microsoft publishes Azure Verified Modules (AVM) for Foundry, but they differ between the two languages:

- The **Foundry pattern module** exists in both: Bicep `avm/ptn/ai-ml/ai-foundry` (0.7.1) and Terraform `Azure/avm-ptn-aiml-ai-foundry/azurerm` (0.14.0). The Bicep module creates one project; the Terraform module creates any number.
- The broader **AI landing-zone module** is published for Terraform but is still only proposed for Bicep.

Tool governance in Foundry has two independent controls: an Azure Policy checked when an agent is saved, and the project's `toolControls` property checked at run time. Both are in preview.

## Options

| Option | Trade-off |
| --- | --- |
| Hand-written resources in both languages | Full control; more code to maintain, and no benefit from Microsoft's maintained modules |
| AI landing-zone module | Most complete; Terraform only, so the two deployments would differ in scope |
| **Foundry pattern module in both, plus a shared configuration file** | Same scope in both languages; small amount of extra code where the Bicep module stops |

## Decision

- **One configuration file per entity** ([`infra/config/`](../../infra/config/)), validated by a JSON schema and by [`check_infra_config.py`](../../tools/check_infra_config.py). Both Bicep (`loadJsonContent`) and Terraform (`jsondecode(file())`) read it. Policy parameters, network ranges, models and tool lists are defined once.
- **Foundry pattern module in both languages**, pinned to an exact version. Network, DNS, logs and policy are written directly, because they are short and easier to read than another module layer.
- **Bicep:** a small module adapted from the pattern's internal project code (MIT licence, attributed in the file) creates the second and later projects, and applies `toolControls` to every project, including the first one, which the pattern creates.
- **CI gets *Foundry User*, not *Foundry Project Manager*:** it can write agents but not the project, so the pipeline that ships agents cannot switch off the tool controls.
- **Both tool controls, kept aligned:** the approved-tools policy (effect from the configuration, `Deny` in the examples) at the Foundry account, and `toolControls` with `defaultAction: Deny` on every project. The configuration check fails if a project allows a tool that the policy does not approve.
- **Policy at two scopes:** a platform initiative assigned to the subscription (regions, private access, no key access to Foundry, deployment types, Foundry diagnostic logs), and data-plane policies (tools, models) assigned at the Foundry account, as Microsoft recommends for those.

## Consequences

- **Good:** an organisation can choose either language and get the same controls; a change to an allowed tool or region is made once and reviewed once.
- **Good:** the custom code is small. Everything that is not specific to governance comes from Microsoft-maintained modules.
- **Bad:** in Bicep, the first project is declared twice: by the pattern module and by `governed-project.bicep`, which updates it in place to add `toolControls`. The two declarations must keep the same display name and description, which they do because both read the configuration file.
- **Bad:** the modules write projects without `toolControls`. If Azure treats that as clearing it, the runtime allow-list is off until the governance code writes it again. Each deployment ends by reading the property back.
- **Bad:** `toolControls` and the approved-tools policy are previews. The API version is pinned; recheck both before each release.
- **Watch:** when the Bicep AI landing-zone module is published, reassess whether both languages can move to it.

## Sources

Checked 2026-11-23: [Govern tools in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/control-plane/govern-tools); [Bicep Foundry pattern module](https://github.com/Azure/bicep-registry-modules/tree/main/avm/ptn/ai-ml/ai-foundry); [Terraform Foundry pattern module](https://github.com/Azure/terraform-azurerm-avm-ptn-aiml-ai-foundry); [Azure Verified Modules](https://azure.github.io/Azure-Verified-Modules/).
