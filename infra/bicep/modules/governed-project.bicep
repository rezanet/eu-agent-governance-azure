// SPDX-License-Identifier: Apache-2.0 AND MIT
// A governed Foundry project: one per high-risk agent (ADR 0002).
//
// Adapted from the internal project module of Azure Verified Modules
// avm/ptn/ai-ml/ai-foundry 0.7.1 (Copyright (c) Microsoft Corporation, MIT License),
// which is not published on its own. MIT licence text: LICENSES/MIT-AVM.txt.
// Changes: runtime tool allow-list (toolControls),
// role for the CI deployment identity, and an update-only mode for the project that the
// pattern module already created.
//
// Controls: C-TOOL-01 (runtime allow-list), C-REG-01 (CI writes agents), C-ID-01.

@description('Name of the existing Foundry account.')
param accountName string

param location string
param tags object

@description('One entry of the projects list in the platform configuration.')
param project object

@description('false for the first project, which the pattern module created with its connections and capability host; this module then only applies the tool controls.')
param createProject bool

@description('Names of the agent data resources created by the pattern module.')
param storageAccountName string
param aiSearchName string
param cosmosDbName string

@description('Object ID of the CI identity that deploys agents. Empty to skip.')
param deploymentPrincipalId string = ''

// Built-in role definition IDs. Use IDs, not names: the Foundry roles were renamed in 2026.
var roles = {
  foundryUser: '53ca6127-db72-4b80-b1b0-d745d6d5456d'
  cosmosDbOperator: '230815da-be43-4aae-9cb4-875f7bd000aa'
  storageBlobDataContributor: 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
  storageBlobDataOwner: 'b7e6dc6d-f1e8-4753-8033-0f276bb0955b'
  searchIndexDataContributor: '8ebe5a00-799e-43f5-93ac-243d3dce84a7'
  searchServiceContributor: '7ca78c08-252a-4471-8644-bb5ff32d4ba0'
}

resource account 'Microsoft.CognitiveServices/accounts@2025-12-01' existing = {
  name: accountName
}

resource storageAccount 'Microsoft.Storage/storageAccounts@2025-01-01' existing = {
  name: storageAccountName
}

resource aiSearch 'Microsoft.Search/searchServices@2025-05-01' existing = {
  name: aiSearchName
}

resource cosmosDb 'Microsoft.DocumentDB/databaseAccounts@2025-04-15' existing = {
  name: cosmosDbName
}

// toolControls is the runtime allow-list. With defaultAction Deny, an agent in this project can
// only use the listed tools, whatever its saved definition says. Preview API.
#disable-next-line BCP081
resource governedProject 'Microsoft.CognitiveServices/accounts/projects@2026-09-15-preview' = {
  parent: account
  name: project.name
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    displayName: project.displayName
    description: project.description
    // Documented for this API version but not yet in the Bicep type library.
    #disable-next-line BCP037
    toolControls: {
      defaultAction: 'Deny'
      allowedTools: project.allowedTools
    }
  }
}

// --- Only for projects this module creates: connections and capability host -----------------

resource cosmosOperator 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (createProject) {
  scope: cosmosDb
  name: guid(cosmosDb.id, roles.cosmosDbOperator, project.name)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.cosmosDbOperator)
    principalId: governedProject.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource blobContributor 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (createProject) {
  scope: storageAccount
  name: guid(storageAccount.id, roles.storageBlobDataContributor, project.name)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.storageBlobDataContributor)
    principalId: governedProject.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource searchIndexContributor 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (createProject) {
  scope: aiSearch
  name: guid(aiSearch.id, roles.searchIndexDataContributor, project.name)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.searchIndexDataContributor)
    principalId: governedProject.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource searchServiceContributor 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (createProject) {
  scope: aiSearch
  name: guid(aiSearch.id, roles.searchServiceContributor, project.name)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.searchServiceContributor)
    principalId: governedProject.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource cosmosConnection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-12-01' = if (createProject) {
  parent: governedProject
  name: cosmosDb.name
  dependsOn: [cosmosOperator]
  properties: {
    category: 'CosmosDB'
    target: cosmosDb.properties.documentEndpoint
    authType: 'AAD'
    metadata: {
      ApiType: 'Azure'
      ResourceId: cosmosDb.id
      location: cosmosDb.location
    }
  }
}

resource storageConnection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-12-01' = if (createProject) {
  parent: governedProject
  name: storageAccount.name
  dependsOn: [blobContributor, cosmosConnection]
  properties: {
    category: 'AzureStorageAccount'
    target: storageAccount.properties.primaryEndpoints.blob
    authType: 'AAD'
    metadata: {
      ApiType: 'Azure'
      ResourceId: storageAccount.id
      location: storageAccount.location
    }
  }
}

resource searchConnection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-12-01' = if (createProject) {
  parent: governedProject
  name: aiSearch.name
  dependsOn: [searchIndexContributor, searchServiceContributor, storageConnection]
  properties: {
    category: 'CognitiveSearch'
    target: 'https://${aiSearch.name}.search.windows.net/'
    authType: 'AAD'
    metadata: {
      ApiType: 'Azure'
      ResourceId: aiSearch.id
      location: aiSearch.location
    }
  }
}

// The capability host tells Agent Service to keep this project's threads, files and vectors in
// the organisation's own Cosmos DB, Storage and AI Search (standard agent setup).
resource capabilityHost 'Microsoft.CognitiveServices/accounts/projects/capabilityHosts@2025-12-01' = if (createProject) {
  parent: governedProject
  name: 'chagent${replace(project.name, '-', '')}'
  dependsOn: [cosmosConnection, storageConnection, searchConnection]
  properties: {
    #disable-next-line BCP037
    capabilityHostKind: 'Agents'
    threadStorageConnections: [cosmosDb.name]
    vectorStoreConnections: [aiSearch.name]
    storageConnections: [storageAccount.name]
  }
}

// After the capability host exists, grant data-plane access to the containers and database it
// created. Their names derive from the project's internal ID, as in the AVM module.
#disable-next-line BCP053
var internalId = governedProject.properties.internalId
var workspaceId = '${substring(internalId, 0, 8)}-${substring(internalId, 8, 4)}-${substring(internalId, 12, 4)}-${substring(internalId, 16, 4)}-${substring(internalId, 20, 12)}'

resource blobOwner 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (createProject) {
  scope: storageAccount
  name: guid(storageAccount.id, roles.storageBlobDataOwner, project.name)
  dependsOn: [capabilityHost]
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.storageBlobDataOwner)
    principalId: governedProject.identity.principalId
    principalType: 'ServicePrincipal'
    conditionVersion: '2.0'
    condition: '((!(ActionMatches{\'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/tags/read\'}) AND !(ActionMatches{\'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/filter/action\'}) AND !(ActionMatches{\'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/tags/write\'})) OR (@Resource[Microsoft.Storage/storageAccounts/blobServices/containers:name] StringStartsWithIgnoreCase \'${workspaceId}\' AND @Resource[Microsoft.Storage/storageAccounts/blobServices/containers:name] StringLikeIgnoreCase \'*-azureml-agent\'))'
  }
}

var cosmosContainers = ['thread-message-store', 'system-thread-message-store', 'agent-entity-store']

@batchSize(1)
resource cosmosDataAccess 'Microsoft.DocumentDB/databaseAccounts/sqlRoleAssignments@2025-04-15' = [
  for container in cosmosContainers: if (createProject) {
    parent: cosmosDb
    name: guid(cosmosDb.id, container, project.name)
    dependsOn: [capabilityHost]
    properties: {
      // Built-in Cosmos DB Data Contributor, scoped to one container.
      roleDefinitionId: '${cosmosDb.id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000002'
      principalId: governedProject.identity.principalId
      scope: '${cosmosDb.id}/dbs/enterprise_memory/colls/${workspaceId}-${container}'
    }
  }
]

// --- Every project: the CI identity writes agents ----------------------------------------------
// Foundry User has the data actions to create and change agents, but cannot change the project,
// so CI cannot switch off toolControls. Granting roles to agent identities is a separate,
// privileged step that this code does not do.

resource ciAgentWriter 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(deploymentPrincipalId)) {
  scope: governedProject
  name: guid(governedProject.id, roles.foundryUser, deploymentPrincipalId)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.foundryUser)
    principalId: deploymentPrincipalId
    principalType: 'ServicePrincipal'
    description: 'CI deploys agents from the repository (C-REG-01).'
  }
}

output id string = governedProject.id
output name string = governedProject.name
output principalId string = governedProject.identity.principalId
