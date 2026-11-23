# SPDX-License-Identifier: Apache-2.0

variable "config_file" {
  type        = string
  description = "Path to the platform configuration file (infra/config/*.json), shared with the Bicep deployment."
}

variable "subscription_id" {
  type        = string
  description = "Subscription of the agent landing zone."
}

variable "resource_group_name" {
  type        = string
  description = "Existing resource group for the platform."
}

variable "deployment_principal_id" {
  type        = string
  default     = ""
  description = "Object ID of the CI identity that deploys agents (C-REG-01). Empty to skip the role assignment."
}

variable "enable_telemetry" {
  type        = bool
  default     = true
  description = "Send anonymous usage telemetry for Azure Verified Modules."
}
