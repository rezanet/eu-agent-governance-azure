# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: A policy, not a promise. In Deny mode, the wrong region or a public endpoint is refused.
# ========================================================================================
# Platform policy for the agent landing-zone subscription (C-POL-01). Equivalent to
# infra/bicep/policy.bicep. In an enterprise landing zone, assign at the management group.

locals {
  custom_policy   = jsondecode(file("${path.module}/../policy/model-deployment-type.json"))
  platform_effect = { value = "[parameters('effect')]" }
  initiative_members = {
    "allowed-locations" = {
      id     = local.builtin_policy.allowed_locations
      params = { listOfAllowedLocations = { value = "[parameters('allowedLocations')]" }, effect = local.platform_effect }
    }
    "ai-services-no-key-access"    = { id = local.builtin_policy.ai_services_no_key_access, params = { effect = local.platform_effect } }
    "ai-services-restrict-network" = { id = local.builtin_policy.ai_services_restrict_network, params = { effect = local.platform_effect } }
    "storage-no-public-access"     = { id = local.builtin_policy.storage_no_public_access, params = { effect = local.platform_effect } }
    "key-vault-no-public-access"   = { id = local.builtin_policy.key_vault_no_public_access, params = { effect = local.platform_effect } }
    "cosmos-db-no-public-access"   = { id = local.builtin_policy.cosmos_db_no_public_access, params = { effect = local.platform_effect } }
    "search-no-public-access"      = { id = local.builtin_policy.search_no_public_access, params = { effect = local.platform_effect } }
    "ai-services-diagnostic-logs"  = { id = local.builtin_policy.ai_services_diagnostic_logs, params = { effect = { value = "AuditIfNotExists" } } }
  }
}

resource "azurerm_policy_definition" "deployment_type" {
  name         = local.custom_policy.name
  policy_type  = "Custom"
  mode         = local.custom_policy.properties.mode
  display_name = local.custom_policy.properties.displayName
  description  = local.custom_policy.properties.description
  metadata     = jsonencode(local.custom_policy.properties.metadata)
  parameters   = jsonencode(local.custom_policy.properties.parameters)
  policy_rule  = jsonencode(local.custom_policy.properties.policyRule)
}

resource "azurerm_policy_set_definition" "platform" {
  name         = "eu-agentgov-platform"
  policy_type  = "Custom"
  display_name = "EU agent governance: platform baseline"
  description  = "Regions, private networking, no key access to Foundry, approved model deployment types and Foundry diagnostic logs for an AI agent platform. Source: https://github.com/rezanet/eu-agent-governance-azure"
  metadata     = jsonencode({ category = "AI agent governance", version = "1.0.0" })
  parameters = jsonencode({
    allowedLocations = { type = "Array" }
    allowedSkuNames  = { type = "Array" }
    effect           = { type = "String", allowedValues = ["Audit", "Deny"] }
  })

  dynamic "policy_definition_reference" {
    for_each = local.initiative_members
    content {
      reference_id         = policy_definition_reference.key
      policy_definition_id = "/providers/Microsoft.Authorization/policyDefinitions/${policy_definition_reference.value.id}"
      parameter_values     = jsonencode(policy_definition_reference.value.params)
    }
  }

  policy_definition_reference {
    reference_id         = "model-deployment-type"
    policy_definition_id = azurerm_policy_definition.deployment_type.id
    parameter_values = jsonencode({
      allowedSkuNames = { value = "[parameters('allowedSkuNames')]" }
      effect          = local.platform_effect
    })
  }
}

resource "azurerm_subscription_policy_assignment" "platform" {
  name                 = "eu-agentgov-platform"
  display_name         = "EU agent governance: platform baseline (${local.config.entity})"
  subscription_id      = "/subscriptions/${var.subscription_id}"
  policy_definition_id = azurerm_policy_set_definition.platform.id
  parameters = jsonencode({
    allowedLocations = { value = local.config.allowedLocations }
    allowedSkuNames  = { value = local.config.allowedDeploymentSkus }
    effect           = { value = local.config.platformPolicyEffect }
  })

  non_compliance_message {
    content = "Blocked by the agent platform baseline (eu-agent-governance-azure, control C-POL-01)."
  }
}
