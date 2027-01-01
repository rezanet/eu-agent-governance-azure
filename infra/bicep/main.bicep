// SPDX-License-Identifier: Apache-2.0
// ========================================================================================
// KEY IDEA: One platform per legal entity, because the duties attach to the entity.
// ========================================================================================
// Governed agent platform for one legal entity: private Foundry account with standard agent
// setup, one project per high-risk agent with a runtime tool allow-list, logs, and the
// data-plane policies that check agents and model deployments.
//
// Deploy at resource-group scope, after policy.bicep at subscription scope:
//   az deployment group create -g <rg> -f infra/bicep/main.bicep -p infra/bicep/musterbank.bicepparam
//
// The configuration file (infra/config/*.json) is shared with the Terraform deployment.

targetScope = 'resourceGroup'

@description('Platform configuration. See infra/config/schema.json.')
param config object

@description('Object ID of the CI identity that deploys agents (C-REG-01). Empty to skip the role assignment.')
param deploymentPrincipalId string = ''

@description('Send anonymous usage telemetry for Azure Verified Modules.')
param enableTelemetry bool = true

var location = config.location
var tags = union(config.?tags ?? {}, {
  'managed-by': 'eu-agent-governance-azure'
  entity: config.entity
})

// Built-in policy definitions evaluated on the Foundry data plane (agents, deployments).
// Verified in Azure/azure-policy on 2026-11-23.
var dataPlanePolicies = {
  approvedTools: 'e7352ad2-6c86-4a07-9573-47f67b557ba8' // [Preview] agents and toolboxes: approved tools only
  approvedModels: 'aafe3651-cb78-4f68-9f81-e7e41509110f' // Foundry model deployments: approved models only
  modelEligibility: '8791d062-ba96-4c34-b604-8538f7e30ca0' // Foundry model deployments: eligibility requirements
}

module network 'modules/network.bicep' = {
  name: 'network-${config.name}'
  params: {
    name: config.name
    location: location
    tags: tags
    network: config.network
  }
}

// Evidence layer (C-LOG-01): Log Analytics with retention of at least six months for high-risk agents.
resource logs 'Microsoft.OperationalInsights/workspaces@2025-02-01' = {
  name: 'log-${config.name}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: config.logRetentionDays
    features: {
      // Entra ID only; no workspace shared keys.
      disableLocalAuth: true
    }
    // Public endpoints stay open until Azure Monitor Private Link Scope is added (see infra/README.md).
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

var firstProject = config.projects[0]

// Set the account name here so that the policy assignments and diagnostic settings below can
// target it; Bicep needs that scope before the deployment starts.
var accountName = 'ai${config.name}${substring(uniqueString(subscription().id, resourceGroup().name, config.name), 0, 5)}'

// Azure Verified Module: Foundry account, standard agent setup (own Storage, AI Search,
// Cosmos DB, Key Vault), private endpoints, agent subnet injection and the first project.
module foundry 'br/public:avm/ptn/ai-ml/ai-foundry:0.7.1' = {
  name: 'foundry-${config.name}'
  params: {
    baseName: config.name
    location: location
    tags: tags
    enableTelemetry: enableTelemetry
    includeAssociatedResources: true
    privateEndpointSubnetResourceId: network.outputs.privateEndpointSubnetId
    aiModelDeployments: [
      for d in config.modelDeployments: {
        name: d.name
        model: {
          format: 'OpenAI'
          name: d.model
          version: d.version
        }
        sku: {
          name: d.sku
          capacity: d.capacity
        }
        // Pin the version: an automatic upgrade is a change to a high-risk system (C-MOD-01).
        versionUpgradeOption: 'NoAutoUpgrade'
      }
    ]
    aiFoundryConfiguration: {
      accountName: accountName
      disableLocalAuth: true
      allowProjectManagement: true
      createCapabilityHosts: true
      networking: {
        agentServiceSubnetResourceId: network.outputs.agentSubnetId
        cognitiveServicesPrivateDnsZoneResourceId: network.outputs.dnsZoneIds.cognitiveServices
        openAiPrivateDnsZoneResourceId: network.outputs.dnsZoneIds.openAi
        aiServicesPrivateDnsZoneResourceId: network.outputs.dnsZoneIds.aiServices
      }
      project: {
        name: firstProject.name
        displayName: firstProject.displayName
        desc: firstProject.description
      }
    }
    keyVaultConfiguration: {
      privateDnsZoneResourceId: network.outputs.dnsZoneIds.keyVault
    }
    aiSearchConfiguration: {
      privateDnsZoneResourceId: network.outputs.dnsZoneIds.search
    }
    storageAccountConfiguration: {
      blobPrivateDnsZoneResourceId: network.outputs.dnsZoneIds.blob
    }
    cosmosDbConfiguration: {
      privateDnsZoneResourceId: network.outputs.dnsZoneIds.cosmosDb
    }
  }
}

// One project per agent. The first already exists (created by the pattern module), so the
// module only applies its tool controls; the others are created with their own connections.
@batchSize(1)
module projects 'modules/governed-project.bicep' = [
  for (project, i) in config.projects: {
    name: 'project-${project.name}'
    params: {
      accountName: accountName
      location: location
      tags: tags
      project: project
      createProject: i > 0
      storageAccountName: foundry.outputs.storageAccountName
      aiSearchName: foundry.outputs.aiSearchName
      cosmosDbName: foundry.outputs.cosmosAccountName
      deploymentPrincipalId: deploymentPrincipalId
    }
  }
]

module dataDiagnostics 'modules/diagnostics.bicep' = {
  name: 'diagnostics-${config.name}'
  params: {
    workspaceId: logs.id
    aiSearchName: foundry.outputs.aiSearchName
    cosmosDbName: foundry.outputs.cosmosAccountName
    keyVaultName: foundry.outputs.keyVaultName
  }
}

resource account 'Microsoft.CognitiveServices/accounts@2025-12-01' existing = {
  name: accountName
}

resource accountDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'to-${logs.name}'
  scope: account
  dependsOn: [foundry]
  properties: {
    workspaceId: logs.id
    logs: [
      { categoryGroup: 'allLogs', enabled: true }
    ]
    metrics: [
      { category: 'AllMetrics', enabled: true }
    ]
  }
}

// Save-time checks on the data plane, assigned at the account as Microsoft recommends.
// C-TOOL-01 / C-POL-01: agents and toolboxes may only be saved with approved tools.
resource approvedTools 'Microsoft.Authorization/policyAssignments@2024-04-01' = {
  name: 'agentgov-approved-tools'
  scope: account
  dependsOn: [foundry]
  properties: {
    displayName: 'Agents and toolboxes use only approved tools'
    policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', dataPlanePolicies.approvedTools)
    parameters: {
      effect: { value: config.toolPolicy.effect }
      approvedToolTypes: { value: config.toolPolicy.approvedToolTypes }
      approvedMcpEndpoints: { value: config.toolPolicy.approvedMcpEndpoints }
      approvedMcpConnectors: { value: [] }
    }
  }
}

// C-MOD-01: only approved models, distributed directly by Azure, and no preview models if set.
resource approvedModels 'Microsoft.Authorization/policyAssignments@2024-04-01' = {
  name: 'agentgov-approved-models'
  scope: account
  dependsOn: [foundry]
  properties: {
    displayName: 'Model deployments use only approved models'
    policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', dataPlanePolicies.approvedModels)
    parameters: {
      effect: { value: config.modelPolicy.effect }
      allowedPublishers: { value: config.modelPolicy.allowedPublishers }
      allowedAssetIds: { value: config.modelPolicy.allowedAssetIds }
    }
  }
}

resource modelEligibility 'Microsoft.Authorization/policyAssignments@2024-04-01' = {
  name: 'agentgov-model-eligibility'
  scope: account
  dependsOn: [foundry]
  properties: {
    displayName: 'Model deployments meet eligibility requirements'
    policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', dataPlanePolicies.modelEligibility)
    parameters: {
      effect: { value: config.modelPolicy.effect }
      onlyAllowDirectFromAzure: { value: true }
      denyPreviewModels: { value: config.modelPolicy.denyPreviewModels }
    }
  }
}

output foundryAccountName string = accountName
output projectIds array = [for (p, i) in config.projects: projects[i].outputs.id]
output logAnalyticsWorkspaceId string = logs.id
