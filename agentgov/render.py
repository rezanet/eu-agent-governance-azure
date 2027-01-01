# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: Foundry gets what the agent needs to run. The governance record stays in Git.
# ========================================================================================
"""agentgov render: the Foundry prompt-agent definition that a manifest describes.

The output is the body of an agent-version request: definition.kind, model, instructions and
tools. Governance-only fields (writes, the controls, the classification) are not sent to Foundry.
"""

from __future__ import annotations

from agentgov.repo import Repo


def render_definition(repo: Repo, manifest: dict) -> dict:
    definition = manifest["definition"]
    instructions = (repo.root / definition["instructions_file"]).read_text(encoding="utf-8").strip()
    tools = []
    for tool in definition["tools"]:
        if tool["type"] == "mcp":
            tools.append({
                "type": "mcp",
                "server_label": tool["server_label"],
                "server_url": tool["server_url"],
                "allowed_tools": list(tool["allowed_tools"]),
                "require_approval": tool["require_approval"],
                "project_connection_id": tool["project_connection_id"],
            })
        else:
            tools.append({"type": "file_search", "vector_store_ids": list(tool["vector_store_ids"])})
    return {
        "description": manifest["purpose"],
        "definition": {
            "kind": "prompt",
            "model": definition["model"],
            "instructions": instructions,
            "tools": tools,
        },
    }
