<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Infrastructure: governed agent platform

> **One platform, two languages, one configuration file. And the pipeline that ships agents cannot switch off their tool controls.**
>
> **Service as-of date: 2026-11-23.** Nothing in this repository has been deployed by its authors. Deploying creates billable Azure resources. Review the cost note before you start.

This folder turns the [reference architecture](../docs/03-architecture.md) into code for one legal entity: a private Microsoft Foundry account with the standard agent setup, one project per high-risk agent, runtime tool allow-lists, platform policy and logs. It comes in **Bicep** and **Terraform**. Both read the same configuration file and deploy the same design.

## How it fits together

```mermaid
flowchart LR
    CFG["infra/config/&lt;entity&gt;.json<br>shared configuration"] --> CHK["tools/check_infra_config.py<br>schema + consistency checks"]
    CFG --> BICEP["infra/bicep<br>policy.bicep (subscription)<br>main.bicep (resource group)"]
    CFG --> TF["infra/terraform<br>one root module"]
    BICEP --> AZ["Azure: policy, network,<br>Foundry account and projects, logs"]
    TF --> AZ
```

| Folder | Contents |
| --- | --- |
| [`config/`](config/) | [`schema.json`](config/schema.json) and one example per entity: [`musterfirma.json`](config/musterfirma.json) (Agents A and B) and [`musterbank.json`](config/musterbank.json) (Agent C) |
| [`policy/`](policy/) | The one custom policy definition: model deployments only of approved deployment types |
| [`bicep/`](bicep/) | `policy.bicep` (subscription scope), `main.bicep` (resource-group scope), modules, and `.bicepparam` files per entity |
| [`terraform/`](terraform/) | One root module covering both scopes, and `.tfvars` files per entity |

## The configuration contract

The configuration file is the single input. Its main sections:

| Section | Decides | Control |
| --- | --- | --- |
| `location`, `allowedLocations` | Where resources may be created | C-POL-01 |
| `network` | VNet and subnets; the hub firewall that receives the agent subnet's default route | C-NET-01 |
| `modelDeployments`, `allowedDeploymentSkus` | Which models are deployed, and which deployment types policy allows | C-MOD-01, C-POL-01 |
| `projects` | One project per agent, its AI Act risk class, and its **runtime** tool allow-list | C-TOOL-01 |
| `toolPolicy` | The **save-time** tool allow-list checked by Azure Policy | C-TOOL-01, C-POL-01 |
| `modelPolicy` | Approved models; no preview models | C-MOD-01 |
| `platformPolicyEffect` | `Deny` in production; `Audit` to assess impact first | C-POL-01 |
| `logRetentionDays` | Log retention; at least 183 days for high-risk agents | C-LOG-01 |

Check a file before you deploy it:

```bash
pip install -r tools/requirements.txt
python tools/check_infra_config.py
```

Besides the schema, the check confirms that the subnets fit the VNet and the agent subnet is /27 or larger, that logs are kept at least 183 days when a project is high-risk, that every model uses an allowed deployment type and an approved model, and that **each project's runtime allow-list contains only tools that the save-time policy also approves**. CI runs it on every pull request.

## What gets deployed

| Resource | Why | Control |
| --- | --- | --- |
| Policy initiative *EU agent governance: platform baseline*, assigned to the subscription | Approved regions; no public network access on Foundry, Storage, Key Vault, Cosmos DB and AI Search; no key-based access to Foundry; approved deployment types; audit of Foundry diagnostic logs. Keys on the other resources are turned off by the deployment itself, not by policy | C-POL-01 |
| VNet with a delegated agent subnet and a private-endpoint subnet; NSGs; route table to the hub firewall | Agent traffic stays private, and the firewall decides what it can reach | C-NET-01 |
| Seven private DNS zones | Name resolution for the private endpoints | C-NET-01 |
| Foundry account, from the Azure Verified Module, with Entra-only access, no public network access and the agent subnet injected | The model and agent platform | C-ID-01, C-POL-01 |
| Cosmos DB, Storage, AI Search and Key Vault (standard agent setup), private | Conversations, files and vectors stay in the organisation's own resources | C-DP-01 |
| One project per entry in `projects`, with `toolControls` set to deny by default | Runtime tool allow-list per agent | C-TOOL-01 |
| Policy assignments on the Foundry account: approved tools, approved models, model eligibility | Save-time checks on agents and model deployments | C-TOOL-01, C-MOD-01 |
| *Foundry User* role for the CI identity on each project | CI can create and change agents but not the project, so it cannot switch off the tool controls. Removing other writers is an access-review task | C-REG-01 |
| Log Analytics workspace (Entra-only access) and diagnostic settings on the account, AI Search, Cosmos DB and Key Vault | Evidence | C-LOG-01 |

### Two layers of tool control

Foundry offers two separate tool controls, and this design uses both ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/control-plane/govern-tools)):

1. **Save time: Azure Policy.** The built-in policy *Microsoft Foundry agents and toolboxes should only use approved tools* (preview) blocks saving an agent or toolbox whose definition contains an unapproved tool. It does not stop tools at run time, and it does not yet evaluate hosted agents' code or prompt agents that use the Copilot harness.
2. **Run time: project tool controls.** The project property `toolControls` with `defaultAction: Deny` lets agents in the project use only the listed tools, including agent versions saved before the list changed. It has no audit mode.

Neither is a network firewall: hosted-agent code can still make its own outbound calls, which the egress firewall must control. Microsoft advises keeping the two lists aligned; `check_infra_config.py` enforces that.

## Deploy

Prerequisites: an Azure subscription for the agent platform (an application landing zone), an existing resource group in the chosen region, a hub VNet with a firewall (or set `egressFirewallPrivateIp` to `null` and accept that C-NET-01 is not met), and an identity with **Owner** on the subscription, or **Contributor** plus **Resource Policy Contributor** and **Role Based Access Control Administrator**.

With Bicep:

```bash
az deployment sub create -l germanywestcentral \
  -f infra/bicep/policy.bicep -p infra/bicep/policy.musterbank.bicepparam
az deployment group create -g rg-musterbank-agents \
  -f infra/bicep/main.bicep -p infra/bicep/musterbank.bicepparam
```

With Terraform (from `infra/terraform`, after setting the subscription and CI principal in the `.tfvars` file):

```bash
terraform init
terraform plan -var-file=musterbank.tfvars -out=plan.tfplan
terraform apply plan.tfplan
```

Use one tool per environment, not both: they would create the same resources.

### After deployment, before creating agents

The agent subnet's default route points at the hub firewall, so agents cannot work until the hub side is ready. The platform itself deploys without it: Microsoft notes that the subnet configuration takes effect only when the first hosted agent is created. This design uses prompt agents, whose tool calls leave through the same injected subnet, so finish the hub side before creating any agent.

1. **Peering.** With `hubVnetId` set, the deployment creates the spoke side of the peering. The hub team creates the hub side.
2. **Firewall.** Allow the agent subnet to reach `control-<region>.identity.azure.net`, `<region>.login.microsoft.com` and `login.microsoftonline.com`, plus the managed-identity endpoints (or the `AzureActiveDirectory` service tag). Do not apply TLS inspection to this traffic. Without these, agent provisioning and runtime fail ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks#limitations)). Add only the business destinations your tools need, such as the MCP gateway.
3. **DNS.** Link the private DNS zones to your DNS resolution path, or replace them with your hub's zones.
4. **Compliance scan.** Policy assignments can take up to 30 minutes to take effect, so resources created in the same run were not checked. Start a compliance scan (`az policy state trigger-scan`) and review the results.
5. **Verify the tool controls.** Read back each project's `toolControls`. Then check, as Microsoft recommends, that saving an agent with an unapproved tool is blocked and that a tool missing from the project allow-list fails at run time.

### Cost

The largest fixed costs are Azure AI Search (Standard tier, three replicas) and Cosmos DB for the standard agent setup, plus private endpoints and Log Analytics ingestion. Model usage is billed per token. Check the [Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/) for your region before deploying, and delete the resource group when you finish testing.

## Design notes and limits

- **Azure Verified Modules.** Both deployments use the Foundry pattern module (Bicep `avm/ptn/ai-ml/ai-foundry` 0.7.1, Terraform `Azure/avm-ptn-aiml-ai-foundry/azurerm` 0.14.0). The broader AI landing-zone module is published for Terraform but is still only proposed for Bicep, so neither is used. See [ADR-0005](../docs/adr/0005-infrastructure-as-code.md).
- **Bicep creates extra projects itself.** The Bicep pattern module creates one project. [`governed-project.bicep`](bicep/modules/governed-project.bicep), adapted from the module's internal project code, creates the others and applies tool controls to all of them. The Terraform module creates every project.
- **Preview features.** `toolControls` (API version `2026-09-15-preview`) and the approved-tools policy are in preview. Expect changes; recheck them before each release.
- **Tool controls after module updates.** The Foundry modules write each project without `toolControls`. If Azure treats that as clearing the property, the runtime allow-list is off until the governance code writes it again: straight after in Bicep, and only at the next apply in Terraform, when it detects the drift. Read the property back after every deployment (step 5 above).
- **Agent kinds.** A built-in policy can deny agent kinds, for example `hosted`, so that only prompt agents can be created (*[Preview]: Microsoft Foundry agents should not use denied agent kinds*, `b6ca2367-8597-4a3f-ab19-48f58d6d9278`). It is not yet available in Germany West Central, so this code does not assign it ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/how-to/agent-deployment-policy#regional-availability)). Add it when your region supports it.
- **Subnet size.** The examples use a /26 agent subnet. Microsoft's minimum is /27; for production with substantial load it suggests /24 or larger as a starting point. The size cannot be changed later.
- **Telemetry.** `enableTelemetry` (Bicep) and `enable_telemetry` (Terraform) send anonymous usage data for Azure Verified Modules to Microsoft. Set them to `false` if your policy requires.
- **Not included:** the hub network and firewall, the API Management gateway in front of MCP servers ([layer 5](../docs/03-architecture.md#layer-5-tools-and-egress)), Foundry guardrail configuration (the default content filter applies), Application Insights tracing of agent runs, retention and erasure rules on the Cosmos DB thread store, customer-managed keys, Azure Monitor private link for the workspace (its endpoints stay public, with Entra-only access), and the agents themselves, which are defined as [manifests](../agents/README.md) and deployed by the adopter's agent pipeline. Agent identities are created by Foundry when an agent is created, not by this code.
- **Validation, not deployment.** CI builds the Bicep and validates the Terraform against the real modules, but nothing has been deployed. Treat the first deployment as a test in a sandbox subscription.

## Sources

Checked 2026-11-23:

- [Foundry Agent Service: regions](https://learn.microsoft.com/azure/foundry/agents/concepts/limits-quotas-regions#supported-regions) (Germany West Central supports agents with private VNet) and [model availability by region](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability#data-zone-standard)
- [Set up private networking for Foundry Agent Service](https://learn.microsoft.com/azure/foundry/agents/how-to/virtual-networks) and [networking options](https://learn.microsoft.com/azure/foundry/agents/concepts/networking-options#bring-your-own-virtual-network-requirements)
- [Govern tools in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/control-plane/govern-tools)
- [Built-in policies for model deployment](https://learn.microsoft.com/azure/foundry/how-to/model-deployment-policy) and [deployment types](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types)
- [Role-based access control for Microsoft Foundry](https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry)
- [Private endpoint DNS zone values](https://learn.microsoft.com/azure/private-link/private-endpoint-dns#commercial)
- Built-in policy definitions: [Azure/azure-policy](https://github.com/Azure/azure-policy/tree/master/built-in-policies/policyDefinitions)
- Azure Verified Modules: [Bicep registry](https://github.com/Azure/bicep-registry-modules/tree/main/avm/ptn/ai-ml/ai-foundry) and [Terraform module](https://github.com/Azure/terraform-azurerm-avm-ptn-aiml-ai-foundry)
