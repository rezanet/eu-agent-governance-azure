# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: A new version is live at once unless the endpoint is pinned. Pin it before users get access.
# ========================================================================================
"""agentgov deploy: create a new agent version in Foundry from a manifest.

Run only from the CI agent pipeline, whose identity has the Foundry User role on the project
(C-REG-01). Needs the optional dependencies: pip install "agentgov[deploy]".
Not exercised in this repository's CI, which has no Azure credentials.
"""

from __future__ import annotations

from agentgov.render import render_definition
from agentgov.repo import Repo


def deploy(repo: Repo, manifest: dict, project_endpoint: str) -> str:
    # Imported here so that check, report and render work without the Azure SDK.
    from azure.ai.projects import AIProjectClient
    from azure.ai.projects.models import FileSearchTool, MCPTool, PromptAgentDefinition
    from azure.identity import DefaultAzureCredential

    body = render_definition(repo, manifest)["definition"]
    tools = []
    for tool in body["tools"]:
        if tool["type"] == "mcp":
            tools.append(MCPTool(**{k: v for k, v in tool.items() if k != "type"}))
        elif tool["type"] == "file_search":
            tools.append(FileSearchTool(vector_store_ids=tool["vector_store_ids"]))
    with AIProjectClient(endpoint=project_endpoint, credential=DefaultAzureCredential()) as client:
        version = client.agents.create_version(
            agent_name=manifest["name"],
            definition=PromptAgentDefinition(model=body["model"], instructions=body["instructions"], tools=tools),
            description=manifest["purpose"],
        )
    return str(version.version)


PINNING_WARNING = (
    "Foundry serves the latest version by default. A new agent's first version, and every version of an "
    "agent whose endpoint was never pinned, receives traffic at once. For version_policy 'pinned', pin the "
    "endpoint (PATCH /agents/{name}, version_selector with one FixedRatio rule at 100%) before users are "
    "given access, and move the pin only after approval."
)
