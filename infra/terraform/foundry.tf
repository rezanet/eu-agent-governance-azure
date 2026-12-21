# SPDX-License-Identifier: Apache-2.0
# Azure Verified Module: Foundry account, standard agent setup (own Storage, AI Search,
# Cosmos DB, Key Vault), private endpoints, agent subnet injection, and one project per agent.

module "foundry" {
  source  = "Azure/avm-ptn-aiml-ai-foundry/azurerm"
  version = "0.15.1"

  base_name                           = local.config.name
  location                            = local.location
  resource_group_resource_id          = data.azurerm_resource_group.this.id
  enable_telemetry                    = var.enable_telemetry
  tags                                = local.tags
  create_byor                         = true
  create_private_endpoints            = true
  private_endpoint_subnet_resource_id = azurerm_subnet.private_endpoints.id

  ai_foundry = {
    disable_local_auth            = true
    create_ai_agent_service       = true
    public_network_access_enabled = false
    private_dns_zone_resource_ids = [
      azurerm_private_dns_zone.this["open_ai"].id,
      azurerm_private_dns_zone.this["cognitive_services"].id,
      azurerm_private_dns_zone.this["ai_services"].id,
    ]
    network_injections = [{
      scenario                   = "agent"
      subnetArmId                = azurerm_subnet.agents.id
      useMicrosoftManagedNetwork = false
    }]
  }

  ai_model_deployments = {
    for d in local.config.modelDeployments : d.name => {
      name = d.name
      # Pin the version: an automatic upgrade is a change to a high-risk system (C-MOD-01).
      version_upgrade_option = "NoAutoUpgrade"
      model = {
        format  = "OpenAI"
        name    = d.model
        version = d.version
      }
      scale = {
        type     = d.sku
        capacity = d.capacity
      }
    }
  }

  ai_projects = {
    for name, p in local.projects : name => {
      name                       = p.name
      display_name               = p.displayName
      description                = p.description
      create_project_connections = true
      cosmos_db_connection       = { new_resource_map_key = "this" }
      ai_search_connection       = { new_resource_map_key = "this" }
      storage_account_connection = { new_resource_map_key = "this" }
    }
  }

  ai_search_definition = {
    this = {
      private_dns_zone_resource_id = azurerm_private_dns_zone.this["search"].id
      # Entra ID only (C-ID-01). The platform initiative denies public access to AI Search but has
      # no key-access policy for it; the Bicep pattern module also disables keys when private.
      local_authentication_enabled = false
      # Same as the Bicep pattern module, so both deployments are equivalent.
      replica_count = 3
    }
  }
  cosmosdb_definition = {
    this = {
      private_dns_zone_resource_id = azurerm_private_dns_zone.this["cosmos_db"].id
      consistency_level            = "Session"
    }
  }
  key_vault_definition = {
    this = { private_dns_zone_resource_id = azurerm_private_dns_zone.this["key_vault"].id }
  }
  storage_account_definition = {
    this = {
      endpoints = {
        blob = {
          type                         = "blob"
          private_dns_zone_resource_id = azurerm_private_dns_zone.this["blob"].id
        }
      }
    }
  }

  depends_on = [azurerm_private_dns_zone_virtual_network_link.this]
}

# C-TOOL-01: runtime allow-list. With defaultAction Deny, an agent in the project can only use
# the listed tools, whatever its saved definition says. Preview API; updates the project in place.
resource "azapi_update_resource" "tool_controls" {
  for_each = local.projects

  type        = "Microsoft.CognitiveServices/accounts/projects@2026-09-15-preview"
  resource_id = module.foundry.ai_foundry_project_id[each.key]
  body = {
    properties = {
      toolControls = {
        defaultAction = "Deny"
        allowedTools  = each.value.allowedTools
      }
    }
  }
  response_export_values = ["properties.toolControls"]

  # Run after the module has finished all writes to the project (connections, capability host).
  depends_on = [module.foundry]
}

# C-REG-01: the CI identity creates and changes agents. Foundry User has the data actions to
# write agents but cannot change the project itself, so CI cannot switch off toolControls.
# Granting roles to agent identities is a separate, privileged step that this code does not do.
resource "azurerm_role_assignment" "ci_agent_writer" {
  for_each = var.deployment_principal_id == "" ? {} : local.projects

  scope              = module.foundry.ai_foundry_project_id[each.key]
  role_definition_id = "/subscriptions/${var.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/${local.foundry_user_role_id}"
  principal_id       = var.deployment_principal_id
  principal_type     = "ServicePrincipal"
  description        = "CI deploys agents from the repository (C-REG-01)."
}

resource "azurerm_monitor_diagnostic_setting" "foundry" {
  name                       = "to-${azurerm_log_analytics_workspace.this.name}"
  target_resource_id         = module.foundry.ai_foundry_id
  log_analytics_workspace_id = azurerm_log_analytics_workspace.this.id

  enabled_log {
    category_group = "allLogs"
  }
  enabled_metric {
    category = "AllMetrics"
  }
}

# Diagnostic settings for the resources that hold agent data. The platform initiative audits
# diagnostic logs only on the Foundry account; these are set because the evidence needs them.
resource "azurerm_monitor_diagnostic_setting" "agent_data" {
  for_each = {
    ai_search = module.foundry.ai_search_id["this"]
    cosmos_db = module.foundry.cosmos_db_id["this"]
    key_vault = module.foundry.key_vault_id["this"]
  }

  name                       = "to-log-analytics"
  target_resource_id         = each.value
  log_analytics_workspace_id = azurerm_log_analytics_workspace.this.id

  enabled_log {
    category_group = "allLogs"
  }
  enabled_metric {
    category = "AllMetrics"
  }
}

# Save-time checks on the data plane, assigned at the account as Microsoft recommends.
resource "azurerm_resource_policy_assignment" "approved_tools" {
  name                 = "agentgov-approved-tools"
  display_name         = "Agents and toolboxes use only approved tools"
  resource_id          = module.foundry.ai_foundry_id
  policy_definition_id = "/providers/Microsoft.Authorization/policyDefinitions/${local.builtin_policy.approved_tools}"
  parameters = jsonencode({
    effect                = { value = local.config.toolPolicy.effect }
    approvedToolTypes     = { value = local.config.toolPolicy.approvedToolTypes }
    approvedMcpEndpoints  = { value = local.config.toolPolicy.approvedMcpEndpoints }
    approvedMcpConnectors = { value = [] }
  })
}

resource "azurerm_resource_policy_assignment" "approved_models" {
  name                 = "agentgov-approved-models"
  display_name         = "Model deployments use only approved models"
  resource_id          = module.foundry.ai_foundry_id
  policy_definition_id = "/providers/Microsoft.Authorization/policyDefinitions/${local.builtin_policy.approved_models}"
  parameters = jsonencode({
    effect            = { value = local.config.modelPolicy.effect }
    allowedPublishers = { value = local.config.modelPolicy.allowedPublishers }
    allowedAssetIds   = { value = local.config.modelPolicy.allowedAssetIds }
  })
}

resource "azurerm_resource_policy_assignment" "model_eligibility" {
  name                 = "agentgov-model-eligibility"
  display_name         = "Model deployments meet eligibility requirements"
  resource_id          = module.foundry.ai_foundry_id
  policy_definition_id = "/providers/Microsoft.Authorization/policyDefinitions/${local.builtin_policy.model_eligibility}"
  parameters = jsonencode({
    effect                   = { value = local.config.modelPolicy.effect }
    onlyAllowDirectFromAzure = { value = true }
    denyPreviewModels        = { value = local.config.modelPolicy.denyPreviewModels }
  })
}
