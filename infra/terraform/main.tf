# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: One platform per legal entity, because the duties attach to the entity.
# ========================================================================================
# Governed agent platform for one legal entity. Equivalent to infra/bicep/main.bicep and
# policy.bicep, and driven by the same configuration file.

locals {
  config   = jsondecode(file(var.config_file))
  location = local.config.location
  tags = merge(try(local.config.tags, {}), {
    "managed-by" = "eu-agent-governance-azure"
    entity       = local.config.entity
  })
  projects = { for p in local.config.projects : p.name => p }

  # Built-in role and policy definition IDs, verified on 2026-11-23. Role IDs, not names:
  # the Foundry roles were renamed in 2026.
  foundry_user_role_id = "53ca6127-db72-4b80-b1b0-d745d6d5456d"
  builtin_policy = {
    allowed_locations            = "e56962a6-4747-49cd-b67b-bf8b01975c4c"
    ai_services_no_key_access    = "71ef260a-8f18-47b7-abcb-62d0673d94dc"
    ai_services_restrict_network = "037eea7a-bd0a-46c5-9a66-03aea78705d3"
    storage_no_public_access     = "b2982f36-99f2-4db5-8eff-283140c09693"
    key_vault_no_public_access   = "405c5871-3e91-4644-8a63-58e19d68ff5b"
    cosmos_db_no_public_access   = "797b37f7-06b8-444c-b1ad-fc62867f335a"
    search_no_public_access      = "ee980b6d-0eca-4501-8d54-f6290fd512c3"
    ai_services_diagnostic_logs  = "1b4d1c4e-934c-4703-944c-27c82c06bebb"
    approved_tools               = "e7352ad2-6c86-4a07-9573-47f67b557ba8"
    approved_models              = "aafe3651-cb78-4f68-9f81-e7e41509110f"
    model_eligibility            = "8791d062-ba96-4c34-b604-8538f7e30ca0"
  }
}

data "azurerm_resource_group" "this" {
  name = var.resource_group_name
}

# Evidence layer (C-LOG-01): at least six months for high-risk agents (AI Act Art. 26(6)).
resource "azurerm_log_analytics_workspace" "this" {
  name                = "log-${local.config.name}"
  location            = local.location
  resource_group_name = data.azurerm_resource_group.this.name
  sku                 = "PerGB2018"
  retention_in_days   = local.config.logRetentionDays
  tags                = local.tags

  # Entra ID only; no workspace shared keys. Public endpoints stay open until Azure Monitor
  # Private Link Scope is added (see infra/README.md).
  local_authentication_enabled = false
}
