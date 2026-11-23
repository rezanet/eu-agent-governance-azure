// SPDX-License-Identifier: Apache-2.0
// Diagnostic settings for the resources that hold agent data (C-LOG-01, C-DP-01). The platform
// initiative audits diagnostic logs only on the Foundry account; these settings are set here
// because the evidence needs them, not because policy checks them.

param workspaceId string
param aiSearchName string
param cosmosDbName string
param keyVaultName string

resource aiSearch 'Microsoft.Search/searchServices@2025-05-01' existing = {
  name: aiSearchName
}

resource cosmosDb 'Microsoft.DocumentDB/databaseAccounts@2025-04-15' existing = {
  name: cosmosDbName
}

resource keyVault 'Microsoft.KeyVault/vaults@2024-11-01' existing = {
  name: keyVaultName
}

var settings = {
  workspaceId: workspaceId
  logs: [
    { categoryGroup: 'allLogs', enabled: true }
  ]
  metrics: [
    { category: 'AllMetrics', enabled: true }
  ]
}

resource searchDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'to-log-analytics'
  scope: aiSearch
  properties: settings
}

resource cosmosDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'to-log-analytics'
  scope: cosmosDb
  properties: settings
}

resource keyVaultDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'to-log-analytics'
  scope: keyVault
  properties: settings
}
