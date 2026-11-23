# SPDX-License-Identifier: Apache-2.0
# Spoke network: delegated agent subnet, private-endpoint subnet, optional default route to a
# hub firewall, and private DNS zones. Controls: C-NET-01, C-POL-01.

locals {
  network      = local.config.network
  use_firewall = try(local.network.egressFirewallPrivateIp, null) != null
  dns_zones = {
    cognitive_services = "privatelink.cognitiveservices.azure.com"
    open_ai            = "privatelink.openai.azure.com"
    ai_services        = "privatelink.services.ai.azure.com"
    search             = "privatelink.search.windows.net"
    cosmos_db          = "privatelink.documents.azure.com"
    blob               = "privatelink.blob.core.windows.net"
    key_vault          = "privatelink.vaultcore.azure.net"
  }
}

resource "azurerm_virtual_network" "this" {
  name                = "vnet-${local.config.name}"
  location            = local.location
  resource_group_name = data.azurerm_resource_group.this.name
  address_space       = [local.network.vnetAddressPrefix]
  tags                = local.tags
}

# Foundry Agent Service needs a dedicated subnet delegated to Microsoft.App/environments,
# /27 or larger. Its size cannot be changed after the account uses it.
resource "azurerm_subnet" "agents" {
  name                 = "snet-agents"
  resource_group_name  = data.azurerm_resource_group.this.name
  virtual_network_name = azurerm_virtual_network.this.name
  address_prefixes     = [local.network.agentSubnetPrefix]

  delegation {
    name = "Microsoft.App.environments"
    service_delegation {
      name    = "Microsoft.App/environments"
      actions = ["Microsoft.Network/virtualNetworks/subnets/join/action"]
    }
  }
}

resource "azurerm_subnet" "private_endpoints" {
  name                              = "snet-private-endpoints"
  resource_group_name               = data.azurerm_resource_group.this.name
  virtual_network_name              = azurerm_virtual_network.this.name
  address_prefixes                  = [local.network.privateEndpointSubnetPrefix]
  private_endpoint_network_policies = "Enabled"
}

resource "azurerm_network_security_group" "agents" {
  name                = "nsg-${local.config.name}-agents"
  location            = local.location
  resource_group_name = data.azurerm_resource_group.this.name
  tags                = local.tags
}

resource "azurerm_network_security_group" "private_endpoints" {
  name                = "nsg-${local.config.name}-endpoints"
  location            = local.location
  resource_group_name = data.azurerm_resource_group.this.name
  tags                = local.tags
}

resource "azurerm_subnet_network_security_group_association" "agents" {
  subnet_id                 = azurerm_subnet.agents.id
  network_security_group_id = azurerm_network_security_group.agents.id
}

resource "azurerm_subnet_network_security_group_association" "private_endpoints" {
  subnet_id                 = azurerm_subnet.private_endpoints.id
  network_security_group_id = azurerm_network_security_group.private_endpoints.id
}

# The hub firewall decides which destinations agents may reach (FQDN allow-list).
resource "azurerm_route_table" "agents" {
  count = local.use_firewall ? 1 : 0

  name                          = "rt-${local.config.name}-agents"
  location                      = local.location
  resource_group_name           = data.azurerm_resource_group.this.name
  bgp_route_propagation_enabled = false
  tags                          = local.tags

  route {
    name                   = "default-to-hub-firewall"
    address_prefix         = "0.0.0.0/0"
    next_hop_type          = "VirtualAppliance"
    next_hop_in_ip_address = local.network.egressFirewallPrivateIp
  }
}

resource "azurerm_subnet_route_table_association" "agents" {
  count = local.use_firewall ? 1 : 0

  subnet_id      = azurerm_subnet.agents.id
  route_table_id = azurerm_route_table.agents[0].id
}

# Spoke side of the hub peering. The hub team creates the hub side, then allows the platform's
# outbound destinations on the firewall before agents are created.
resource "azurerm_virtual_network_peering" "to_hub" {
  count = try(local.network.hubVnetId, null) != null ? 1 : 0

  name                         = "peer-to-hub"
  resource_group_name          = data.azurerm_resource_group.this.name
  virtual_network_name         = azurerm_virtual_network.this.name
  remote_virtual_network_id    = local.network.hubVnetId
  allow_virtual_network_access = true
  allow_forwarded_traffic      = true
  allow_gateway_transit        = false
  use_remote_gateways          = false
}

resource "azurerm_private_dns_zone" "this" {
  for_each = local.dns_zones

  name                = each.value
  resource_group_name = data.azurerm_resource_group.this.name
  tags                = local.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "this" {
  for_each = local.dns_zones

  name                  = "link-${local.config.name}"
  resource_group_name   = data.azurerm_resource_group.this.name
  private_dns_zone_name = azurerm_private_dns_zone.this[each.key].name
  virtual_network_id    = azurerm_virtual_network.this.id
  registration_enabled  = false
  tags                  = local.tags
}
