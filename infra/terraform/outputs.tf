# SPDX-License-Identifier: Apache-2.0

output "foundry_account_name" {
  description = "Name of the Foundry account."
  value       = module.foundry.ai_foundry_name
}

output "project_ids" {
  description = "Resource IDs of the governed projects, by project name."
  value       = module.foundry.ai_foundry_project_id
}

output "tool_controls" {
  description = "Runtime tool allow-list stored on each project."
  value       = { for k, v in azapi_update_resource.tool_controls : k => v.output.properties.toolControls }
}

output "log_analytics_workspace_id" {
  description = "Workspace that receives the Foundry logs."
  value       = azurerm_log_analytics_workspace.this.id
}
