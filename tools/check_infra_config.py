# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: Catch the mistake in the file, before it becomes a deployment.
# ========================================================================================
"""Check the platform configuration files in infra/config/.

Setup:
    pip install -r tools/requirements.txt

Usage:
    python tools/check_infra_config.py                 # check every infra/config/*.json file
    python tools/check_infra_config.py path/to/x.json  # check the files given

Both the Bicep and the Terraform deployment read these files. This check catches mistakes
before deployment that the schema alone cannot express:

- the file matches infra/config/schema.json;
- the entity exists in governance/organisation.yaml;
- the platform region is one of the allowed regions;
- every model deployment uses an allowed deployment type and an approved model;
- the network fits: the subnets lie inside the VNet, do not overlap, and the agent subnet is /27 or larger;
- each project's runtime allow list (toolControls) only contains tools that the save-time
  policy also approves, so the two controls do not drift apart;
- logs are kept at least 183 days when any project is high-risk (AI Act Art. 26(6)).

It also prints warnings, which do not fail the check, for values that are allowed but weaken the
design: regions outside Europe, non-Data-Zone deployment types, and broad allow-list patterns.
"""

from __future__ import annotations

import ipaddress
import json
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "infra" / "config"
SCHEMA = CONFIG_DIR / "schema.json"
ORGANISATION = ROOT / "governance" / "organisation.yaml"

# Azure regions in European countries, for the warning below. Not an authoritative list of the
# EU Data Boundary; check Microsoft's documentation for that.
EUROPEAN_REGIONS = {
    "austriaeast", "belgiumcentral", "denmarkeast", "francecentral", "francesouth", "germanynorth",
    "germanywestcentral", "italynorth", "northeurope", "norwayeast", "norwaywest", "polandcentral",
    "spaincentral", "swedencentral", "swedensouth", "switzerlandnorth", "switzerlandwest", "westeurope",
}
MIN_HIGH_RISK_RETENTION_DAYS = 183


def warn(message: str) -> None:
    print(f"  warning: {message}")


def endpoint_matches(url: str, pattern: str) -> bool:
    """Azure Policy 'like' semantics: case-insensitive, at most one '*' wildcard."""
    return fnmatchcase(url.lower(), pattern.lower().replace("[", "[[]").replace("?", "[?]"))


def check(path: Path, schema: dict, entities: set[str]) -> list[str]:
    name = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        return [f"{name}: not valid JSON: {error}"]
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    errors = [f"{name}: {'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message}" for e in validator.iter_errors(config)]
    if errors:
        return errors

    problems: list[str] = []
    if config["entity"] not in entities:
        problems.append(f"{name}: entity '{config['entity']}' is not in governance/organisation.yaml")
    if config["location"] not in config["allowedLocations"]:
        problems.append(f"{name}: location '{config['location']}' is not in allowedLocations")
    for region in config["allowedLocations"]:
        if region not in EUROPEAN_REGIONS:
            warn(f"{name}: allowed region '{region}' is not a European region")
    for sku in config["allowedDeploymentSkus"]:
        if not sku.startswith("DataZone"):
            warn(f"{name}: deployment type '{sku}' is not an EU Data Zone type (see ADR-0004)")
    if any(p["riskClass"] == "high-risk" for p in config["projects"]) and (
        config["logRetentionDays"] < MIN_HIGH_RISK_RETENTION_DAYS
    ):
        problems.append(
            f"{name}: logRetentionDays must be at least {MIN_HIGH_RISK_RETENTION_DAYS} "
            "when a project is high-risk (AI Act Art. 26(6): at least six months)"
        )

    approved_assets = config["modelPolicy"]["allowedAssetIds"]
    approved_publishers = config["modelPolicy"]["allowedPublishers"]
    deployment_names = [d["name"] for d in config["modelDeployments"]]
    if len(deployment_names) != len(set(deployment_names)):
        problems.append(f"{name}: model deployment names must be unique")
    for asset in approved_assets:
        if "/models/" not in asset:
            warn(f"{name}: approved asset ID '{asset}' matches broadly; use a full registry path with a trailing slash")
    for deployment in config["modelDeployments"]:
        if deployment["sku"] not in config["allowedDeploymentSkus"]:
            problems.append(f"{name}: deployment '{deployment['name']}' uses '{deployment['sku']}', which policy would deny")
        asset = f"azureml://registries/azure-openai/models/{deployment['model']}/versions/{deployment['version']}"
        # The policy matches asset IDs with 'contains'. Approved publishers cannot be checked
        # offline, so the check only runs when no publisher is approved wholesale.
        if not approved_publishers and not any(a in asset for a in approved_assets):
            problems.append(f"{name}: model '{deployment['model']}' is not in modelPolicy.allowedAssetIds")

    network = config["network"]
    try:
        vnet = ipaddress.ip_network(network["vnetAddressPrefix"])
        agent = ipaddress.ip_network(network["agentSubnetPrefix"])
        endpoints = ipaddress.ip_network(network["privateEndpointSubnetPrefix"])
    except ValueError as error:
        return problems + [f"{name}: network: {error}"]
    for label, subnet in (("agentSubnetPrefix", agent), ("privateEndpointSubnetPrefix", endpoints)):
        if not subnet.subnet_of(vnet):
            problems.append(f"{name}: network.{label} {subnet} is outside the VNet {vnet}")
        if not subnet.is_private:
            problems.append(f"{name}: network.{label} {subnet} must use private address space")
    if agent.overlaps(endpoints):
        problems.append(f"{name}: the agent and private-endpoint subnets overlap")
    if agent.prefixlen > 27:
        problems.append(f"{name}: network.agentSubnetPrefix must be /27 or larger (it cannot be resized later)")
    if network["egressFirewallPrivateIp"] is not None:
        if ipaddress.ip_address(network["egressFirewallPrivateIp"]) in vnet:
            problems.append(f"{name}: the egress firewall must be in the hub, not in the platform VNet")
    if network["egressFirewallPrivateIp"] is None:
        print(f"  note: {name}: no egress firewall; agent-subnet traffic is not forced through a firewall (C-NET-01 not met)")

    names = [p["name"] for p in config["projects"]]
    if len(names) != len(set(names)):
        problems.append(f"{name}: project names must be unique")
    policy = config["toolPolicy"]
    for project in config["projects"]:
        for tool in project["allowedTools"]:
            where = f"{name}: project '{project['name']}'"
            if tool["type"] == "mcp":
                url = tool.get("serverUrl")
                if not url:
                    problems.append(f"{where}: an MCP entry needs a concrete serverUrl")
                elif "mcp" not in policy["approvedToolTypes"] and not any(
                    endpoint_matches(url, p) for p in policy["approvedMcpEndpoints"]
                ):
                    problems.append(f"{where}: MCP server {url} is not approved by toolPolicy.approvedMcpEndpoints")
            else:
                if "serverUrl" in tool:
                    problems.append(f"{where}: serverUrl is only valid for MCP tools")
                if tool["type"] not in policy["approvedToolTypes"]:
                    problems.append(f"{where}: tool type '{tool['type']}' is not in toolPolicy.approvedToolTypes")
    for pattern in policy["approvedMcpEndpoints"]:
        host_part = pattern.split("://", 1)[1]
        if "*" in host_part.split("/", 1)[0]:
            warn(f"{name}: MCP endpoint pattern '{pattern}' has a wildcard in the host name; end the host with '/' first")
    if "mcp" in policy["approvedToolTypes"]:
        problems.append(f"{name}: do not approve the broad 'mcp' type; list MCP endpoints in approvedMcpEndpoints instead")
    return problems


def main(argv: list[str]) -> int:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    organisation = yaml.safe_load(ORGANISATION.read_text(encoding="utf-8"))
    entities = {e["name"] for e in organisation.get("entities", [])}
    paths = [Path(a).resolve() for a in argv] or sorted(p for p in CONFIG_DIR.glob("*.json") if p != SCHEMA)
    if not paths:
        print("No configuration files found.")
        return 1
    problems: list[str] = []
    for path in paths:
        problems += check(path, schema, entities)
    if problems:
        print("Configuration is invalid:", *problems, sep="\n  ")
        return 1
    print(f"{len(paths)} configuration file(s) valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
