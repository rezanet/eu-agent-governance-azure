// SPDX-License-Identifier: Apache-2.0
// ========================================================================================
// KEY IDEA: A policy, not a promise. In Deny mode, the wrong region or a public endpoint is refused.
// ========================================================================================
// Platform policy for the agent landing-zone subscription (C-POL-01): approved EU regions,
// no public network access, no key-based access, approved model deployment types, and audit of
// diagnostic logs. Deploy before main.bicep:
//   az deployment sub create -l <region> -f infra/bicep/policy.bicep -p infra/bicep/policy.musterbank.bicepparam
//
// In an enterprise landing zone, assign the initiative at the management group instead.

targetScope = 'subscription'

@description('Platform configuration. See infra/config/schema.json.')
param config object

var customDefinition = loadJsonContent('../policy/model-deployment-type.json')
var effect = config.platformPolicyEffect

// Built-in definitions, verified in Azure/azure-policy on 2026-11-23.
var builtIn = {
  allowedLocations: 'e56962a6-4747-49cd-b67b-bf8b01975c4c'
  aiServicesNoKeyAccess: '71ef260a-8f18-47b7-abcb-62d0673d94dc'
  aiServicesRestrictNetwork: '037eea7a-bd0a-46c5-9a66-03aea78705d3'
  storageNoPublicAccess: 'b2982f36-99f2-4db5-8eff-283140c09693'
  keyVaultNoPublicAccess: '405c5871-3e91-4644-8a63-58e19d68ff5b'
  cosmosDbNoPublicAccess: '797b37f7-06b8-444c-b1ad-fc62867f335a'
  searchNoPublicAccess: 'ee980b6d-0eca-4501-8d54-f6290fd512c3'
  aiServicesDiagnosticLogs: '1b4d1c4e-934c-4703-944c-27c82c06bebb'
}

resource deploymentType 'Microsoft.Authorization/policyDefinitions@2025-03-01' = {
  name: customDefinition.name
  properties: customDefinition.properties
}

resource initiative 'Microsoft.Authorization/policySetDefinitions@2025-03-01' = {
  name: 'eu-agentgov-platform'
  properties: {
    displayName: 'EU agent governance: platform baseline'
    description: 'Regions, private networking, no key access to Foundry, approved model deployment types and Foundry diagnostic logs for an AI agent platform. Source: https://github.com/rezanet/eu-agent-governance-azure'
    policyType: 'Custom'
    metadata: {
      category: 'AI agent governance'
      version: '1.0.0'
    }
    parameters: {
      allowedLocations: { type: 'Array' }
      allowedSkuNames: { type: 'Array' }
      effect: {
        type: 'String'
        allowedValues: ['Audit', 'Deny']
      }
    }
    policyDefinitions: [
      {
        policyDefinitionReferenceId: 'allowed-locations'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.allowedLocations)
        parameters: {
          listOfAllowedLocations: { value: '[parameters(\'allowedLocations\')]' }
          effect: { value: '[parameters(\'effect\')]' }
        }
      }
      {
        policyDefinitionReferenceId: 'ai-services-no-key-access'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.aiServicesNoKeyAccess)
        parameters: { effect: { value: '[parameters(\'effect\')]' } }
      }
      {
        policyDefinitionReferenceId: 'ai-services-restrict-network'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.aiServicesRestrictNetwork)
        parameters: { effect: { value: '[parameters(\'effect\')]' } }
      }
      {
        policyDefinitionReferenceId: 'storage-no-public-access'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.storageNoPublicAccess)
        parameters: { effect: { value: '[parameters(\'effect\')]' } }
      }
      {
        policyDefinitionReferenceId: 'key-vault-no-public-access'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.keyVaultNoPublicAccess)
        parameters: { effect: { value: '[parameters(\'effect\')]' } }
      }
      {
        policyDefinitionReferenceId: 'cosmos-db-no-public-access'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.cosmosDbNoPublicAccess)
        parameters: { effect: { value: '[parameters(\'effect\')]' } }
      }
      {
        policyDefinitionReferenceId: 'search-no-public-access'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.searchNoPublicAccess)
        parameters: { effect: { value: '[parameters(\'effect\')]' } }
      }
      {
        policyDefinitionReferenceId: 'model-deployment-type'
        policyDefinitionId: deploymentType.id
        parameters: {
          allowedSkuNames: { value: '[parameters(\'allowedSkuNames\')]' }
          effect: { value: '[parameters(\'effect\')]' }
        }
      }
      {
        policyDefinitionReferenceId: 'ai-services-diagnostic-logs'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.aiServicesDiagnosticLogs)
        parameters: { effect: { value: 'AuditIfNotExists' } }
      }
    ]
  }
}

resource assignment 'Microsoft.Authorization/policyAssignments@2024-04-01' = {
  name: 'eu-agentgov-platform'
  properties: {
    displayName: 'EU agent governance: platform baseline (${config.entity})'
    policyDefinitionId: initiative.id
    parameters: {
      allowedLocations: { value: config.allowedLocations }
      allowedSkuNames: { value: config.allowedDeploymentSkus }
      effect: { value: effect }
    }
    nonComplianceMessages: [
      { message: 'Blocked by the agent platform baseline (eu-agent-governance-azure, control C-POL-01).' }
    ]
  }
}

output initiativeId string = initiative.id
output assignmentId string = assignment.id
