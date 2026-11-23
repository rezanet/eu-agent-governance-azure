// SPDX-License-Identifier: Apache-2.0
// Spoke network for the agent platform: delegated agent subnet, private-endpoint subnet,
// optional default route to a hub firewall, and the private DNS zones the platform needs.
// Controls: C-NET-01 (controlled egress), C-POL-01 (no public endpoints).

@description('Short base name used in resource names.')
param name string

param location string
param tags object

@description('The network section of the platform configuration (infra/config/schema.json).')
param network object

// Private DNS zones for the Foundry account and the resources that hold agent data.
// Azure public cloud names; sovereign clouds use different suffixes.
#disable-diagnostics no-hardcoded-env-urls
var dnsZones = {
  cognitiveServices: 'privatelink.cognitiveservices.azure.com'
  openAi: 'privatelink.openai.azure.com'
  aiServices: 'privatelink.services.ai.azure.com'
  search: 'privatelink.search.windows.net'
  cosmosDb: 'privatelink.documents.azure.com'
  blob: 'privatelink.blob.core.windows.net'
  keyVault: 'privatelink.vaultcore.azure.net'
}
#restore-diagnostics no-hardcoded-env-urls

var useFirewall = !empty(network.egressFirewallPrivateIp ?? '')

resource routeTable 'Microsoft.Network/routeTables@2024-05-01' = if (useFirewall) {
  name: 'rt-${name}-agents'
  location: location
  tags: tags
  properties: {
    // The hub firewall decides which destinations agents may reach (FQDN allow-list).
    disableBgpRoutePropagation: true
    routes: [
      {
        name: 'default-to-hub-firewall'
        properties: {
          addressPrefix: '0.0.0.0/0'
          nextHopType: 'VirtualAppliance'
          nextHopIpAddress: network.egressFirewallPrivateIp
        }
      }
    ]
  }
}

resource agentNsg 'Microsoft.Network/networkSecurityGroups@2024-05-01' = {
  name: 'nsg-${name}-agents'
  location: location
  tags: tags
  properties: {
    securityRules: []
  }
}

resource endpointNsg 'Microsoft.Network/networkSecurityGroups@2024-05-01' = {
  name: 'nsg-${name}-endpoints'
  location: location
  tags: tags
  properties: {
    securityRules: []
  }
}

resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: 'vnet-${name}'
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: [network.vnetAddressPrefix]
    }
    subnets: [
      {
        // Foundry Agent Service requires a dedicated subnet delegated to Microsoft.App/environments,
        // /27 or larger. Its size cannot be changed after the account uses it.
        name: 'snet-agents'
        properties: {
          addressPrefix: network.agentSubnetPrefix
          networkSecurityGroup: { id: agentNsg.id }
          routeTable: useFirewall ? { id: routeTable.id } : null
          delegations: [
            {
              name: 'Microsoft.App.environments'
              properties: { serviceName: 'Microsoft.App/environments' }
            }
          ]
        }
      }
      {
        name: 'snet-private-endpoints'
        properties: {
          addressPrefix: network.privateEndpointSubnetPrefix
          networkSecurityGroup: { id: endpointNsg.id }
          privateEndpointNetworkPolicies: 'Enabled'
        }
      }
    ]
  }
}

// Spoke side of the hub peering. The hub team creates the hub side, then allows the platform's
// outbound destinations on the firewall before agents are created.
resource hubPeering 'Microsoft.Network/virtualNetworks/virtualNetworkPeerings@2024-05-01' = if (!empty(network.?hubVnetId ?? '')) {
  parent: vnet
  name: 'peer-to-hub'
  properties: {
    remoteVirtualNetwork: { id: network.?hubVnetId ?? '' }
    allowVirtualNetworkAccess: true
    allowForwardedTraffic: true
    allowGatewayTransit: false
    useRemoteGateways: false
  }
}

resource zones 'Microsoft.Network/privateDnsZones@2024-06-01' = [
  for zone in items(dnsZones): {
    name: zone.value
    location: 'global'
    tags: tags
  }
]

resource zoneLinks 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = [
  for (zone, i) in items(dnsZones): {
    parent: zones[i]
    name: 'link-${name}'
    location: 'global'
    tags: tags
    properties: {
      registrationEnabled: false
      virtualNetwork: { id: vnet.id }
    }
  }
]

output vnetId string = vnet.id
output agentSubnetId string = vnet.properties.subnets[0].id
output privateEndpointSubnetId string = vnet.properties.subnets[1].id
output dnsZoneIds object = toObject(items(dnsZones), z => z.key, z => resourceId('Microsoft.Network/privateDnsZones', z.value))
