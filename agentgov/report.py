# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: "Planned" means planned. A pack that claims everything is done is the least trustworthy one.
# ========================================================================================
"""agentgov report: an evidence pack per agent, built from the repository's governance data.

The pack states what the design requires and what the repository records. It does not query
Azure: live evidence (policy state, sign-in logs, traces) is listed with where to find it.
"""

from __future__ import annotations

import subprocess
from datetime import date
from pathlib import Path

from agentgov.applicability import applicable_controls, binding_bases
from agentgov.checks import Finding
from agentgov.repo import Repo

STATUS_ORDER = {"implemented": 0, "partial": 1, "planned": 2}


def git_commit(root: Path) -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def render_report(repo: Repo, manifest: dict, findings: list[Finding], today: date | None = None) -> str:
    today = today or date.today()
    entity = repo.entities[manifest["entity"]]
    config = repo.config(manifest["config"]) or {}
    c = manifest["classification"]
    controls = applicable_controls(repo.controls, manifest, entity)
    controls.sort(key=lambda x: (STATUS_ORDER[manifest["controls"][x["id"]]["status"]], x["id"]))
    counts = {s: sum(1 for x in controls if manifest["controls"][x["id"]]["status"] == s) for s in STATUS_ORDER}
    errors = [f for f in findings if f.level == "error" and f.agent == manifest["name"]]
    warnings = [f for f in findings if f.level == "warning" and f.agent == manifest["name"]]

    lines = [
        f"# Evidence pack: {manifest['name']}",
        "",
        f"Generated {today.isoformat()} by `agentgov report` from commit `{git_commit(repo.root)}`. "
        f"Regulatory as-of date of the control matrix: {repo.as_of}. Not legal advice.",
        "",
        "## Summary",
        "",
        "| Item | Value |",
        "| --- | --- |",
        f"| Entity | {cell(manifest['entity'])} |",
        f"| Purpose | {cell(manifest['purpose'])} |",
        f"| Owner / sponsor | {cell(manifest['owner']['role'])} / {cell(manifest['sponsor']['role'])} |",
        f"| AI Act risk class | {c['risk_class']}" + (f" (Annex III {c['annex_iii']})" if c.get("annex_iii") else "") + " |",
        f"| AI Act role | {', '.join(c['roles'])} |",
        f"| Classified on | {c['assessed']}; reasoning in `{c['basis']}` |",
        f"| Platform | {cell(manifest['config'])}, project `{manifest['project']}`, region `{config.get('location', '?')}` |",
        f"| Model | `{manifest['definition']['model']}`, endpoint version policy: {manifest['definition']['version_policy']} |",
        f"| Log retention | {config.get('logRetentionDays', '?')} days; logging level: {manifest['data']['logging']} |",
        f"| Manifest check | {'passed' if not errors else f'{len(errors)} error(s)'}, {len(warnings)} warning(s) |",
        f"| Controls | {len(controls)} apply: {counts['implemented']} implemented, {counts['partial']} partial, {counts['planned']} planned |",
        "",
        "## Tools",
        "",
        "| Tool | Allowed operations | Approval | Writes data |",
        "| --- | --- | --- | --- |",
    ]
    for tool in manifest["definition"]["tools"]:
        if tool["type"] == "mcp":
            lines.append(
                f"| MCP `{tool['server_label']}` ({tool['server_url']}) | {', '.join(tool['allowed_tools'])} | "
                f"{tool['require_approval']} | {'yes' if tool['writes'] else 'no'} |"
            )
        else:
            lines.append(f"| `{tool['type']}` | built-in | not applicable | no |")
    if "oversight" in manifest:
        o = manifest["oversight"]
        lines += [
            "",
            "## Human oversight",
            "",
            f"- **Decided by:** {o['decided_by']}",
            f"- **In:** {o['client_application']}",
            f"- **Recorded:** {'; '.join(o['records'])}",
        ]
    lines += [
        "",
        "## Controls",
        "",
        "A date in brackets means the article binds only from that date.",
        "",
        "| Control | Status | Binding legal basis | Evidence or gap |",
        "| --- | --- | --- | --- |",
    ]
    for control in controls:
        claim = manifest["controls"][control["id"]]
        bases = "; ".join(
            f"{b['instrument']} {b['ref']}" + (f" (from {b['applies_from']})" if b.get("applies_from", "") > today.isoformat() else "")
            for b in binding_bases(control, manifest, entity)
        )
        lines.append(
            f"| {control['id']} {cell(control['title'])} | {claim['status']} | {cell(bases) or 'good practice only'} | "
            f"{cell(claim['evidence'])} |"
        )
    lines += [
        "",
        "## Live evidence to attach",
        "",
        "This pack is built from the repository. For an audit, attach the live records it points to:",
        "",
        "- Azure Policy compliance state for the subscription and the Foundry account.",
        "- Microsoft Entra sign-in and audit logs for the agent's identity.",
        "- Foundry traces and tool-gateway logs for the review period.",
        "- Approval and override records from the client application." if "oversight" in manifest else
        "- Records of the human step in the client application, if any.",
        "- The Git history of the manifest and the CI results for each deployed version.",
    ]
    if errors or warnings:
        lines += ["", "## Check findings", ""] + [f"- {f.level}: {f.message}" for f in errors + warnings]
    lines.append("")
    return "\n".join(lines)
