# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: Tooling enforces consistency. Honesty is enforced by review and accountability.
#           This check cannot tell that a manifest is untrue, only that it contradicts itself,
#           the platform or the controls.
# ========================================================================================
"""agentgov check: is each agent manifest complete and consistent with the platform and controls?"""

from __future__ import annotations

import re

from dataclasses import dataclass
from datetime import date
from fnmatch import fnmatchcase
from pathlib import Path

import jsonschema

from agentgov.applicability import applicable_controls, required_flags
from agentgov.repo import Repo


def heading_anchors(path: Path) -> set[str]:
    """GitHub-style anchors of the Markdown headings in a file (outside code fences)."""
    anchors, in_fence = set(), False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        elif not in_fence and re.match(r"^#{1,6} ", line):
            text = re.sub(r"[`*_\[\]()]", "", line.lstrip("#").strip()).lower()
            anchors.add(re.sub(r"[^\w\- ]", "", text).replace(" ", "-"))
    return anchors

MIN_HIGH_RISK_RETENTION_DAYS = 183
REVIEW_AFTER_DAYS = 365
# Tool names that usually change data. A tool with such a name and writes: false gets a warning.
WRITE_VERBS = ("create", "save", "update", "delete", "send", "write", "post", "put", "patch", "submit", "approve", "set")
# Annex III points whose deployers must do a fundamental-rights impact assessment (AI Act Art. 27(1)).
FRIA_POINTS = {"5(b)", "5(c)"}



@dataclass(frozen=True)
class Finding:
    level: str  # "error" or "warning"
    agent: str
    message: str

    def __str__(self) -> str:
        return f"{self.level}: {self.agent}: {self.message}"


def inside(root: Path, relative: str) -> Path | None:
    """The file under the repository root, or None if the path would leave the repository."""
    path = (root / relative).resolve()
    return path if path.is_relative_to(root) else None


def check_all(repo: Repo, manifests: list[tuple[Path, dict]], today: date | None = None) -> list[Finding]:
    today = today or date.today()
    findings: list[Finding] = []
    high_risk_projects: dict[tuple[str, str], str] = {}
    names: dict[str, str] = {}
    for path, manifest in manifests:
        agent = manifest.get("name") or path.parent.name
        found = check_one(repo, path, manifest, today)
        findings += found
        if any(f.level == "error" and f.message.startswith("schema:") for f in found):
            continue
        if manifest["name"] in names:
            findings.append(Finding("error", agent, f"agent name is also used by {names[manifest['name']]}"))
        names[manifest["name"]] = path.as_posix()
        if manifest["classification"]["risk_class"] == "high-risk":
            key = (manifest["config"], manifest["project"])
            if key in high_risk_projects:
                findings.append(Finding(
                    "error", agent,
                    f"project '{manifest['project']}' already holds high-risk agent "
                    f"'{high_risk_projects[key]}'; use one project per high-risk agent (ADR-0002)",
                ))
            high_risk_projects[key] = manifest["name"]
    return findings


def check_one(repo: Repo, path: Path, manifest: dict, today: date) -> list[Finding]:
    agent = manifest.get("name") or path.parent.name
    findings: list[Finding] = []

    def error(message: str) -> None:
        findings.append(Finding("error", agent, message))

    def warning(message: str) -> None:
        findings.append(Finding("warning", agent, message))

    validator = jsonschema.Draft202012Validator(repo.manifest_schema)
    schema_errors = sorted(validator.iter_errors(manifest), key=lambda e: list(e.absolute_path))
    for e in schema_errors:
        location = "/".join(map(str, e.absolute_path)) or "(root)"
        error(f"schema: {location}: {e.message}")
    if schema_errors:
        return findings

    if path.parent.name != manifest["name"]:
        error(f"the manifest folder must be named after the agent ('{manifest['name']}')")

    # --- Entity, platform configuration and project -------------------------------------------
    entity = repo.entities.get(manifest["entity"])
    if entity is None:
        error(f"entity '{manifest['entity']}' is not in governance/organisation.yaml")
        return findings
    config = repo.config(manifest["config"])
    if config is None:
        error(f"platform configuration {manifest['config']} does not exist")
        return findings
    if config["entity"] != manifest["entity"]:
        error(f"{manifest['config']} belongs to '{config['entity']}', not '{manifest['entity']}'")
    projects = {p["name"]: p for p in config["projects"]}
    project = projects.get(manifest["project"])
    if project is None:
        error(f"project '{manifest['project']}' is not in {manifest['config']}")
        return findings

    # --- Classification ------------------------------------------------------------------------
    classification = manifest["classification"]
    high_risk = classification["risk_class"] == "high-risk"
    if project["riskClass"] != classification["risk_class"]:
        error(f"risk class '{classification['risk_class']}' differs from the project's '{project['riskClass']}'")
    if high_risk and "annex_iii" not in classification:
        error("a high-risk agent must name its Annex III point (classification.annex_iii)")
    if not high_risk and "annex_iii" in classification and "provider" in classification["roles"]:
        warning(f"Annex III {classification['annex_iii']} use classified as not high-risk under the AI Act Art. 6(3) "
                "exception: document the assessment and register the system before use (Arts. 6(4), 49(2))")
    try:
        assessed = date.fromisoformat(classification["assessed"])
        if (today - assessed).days > REVIEW_AFTER_DAYS:
            warning(f"classification is older than {REVIEW_AFTER_DAYS} days; reassess it (C-CLS-01)")
        if assessed > today:
            error("classification.assessed is in the future")
    except ValueError:
        error("classification.assessed is not a valid date")
    basis_file, _, basis_anchor = classification["basis"].partition("#")
    basis_path = inside(repo.root, basis_file)
    if basis_path is None or not basis_path.is_file():
        error(f"classification.basis must point to a file in this repository: {classification['basis']}")
    elif basis_anchor and basis_anchor not in heading_anchors(basis_path):
        error(f"classification.basis points to a heading that does not exist: {classification['basis']}")
    known_flags = required_flags(repo.controls)
    for flag in known_flags - set(classification["flags"]):
        error(f"classification.flags must answer '{flag}' (true or false)")
    for flag in set(classification["flags"]) - known_flags:
        error(f"classification.flags has unknown flag '{flag}'")
    flags = classification["flags"]
    point = classification.get("annex_iii")
    if high_risk and point in FRIA_POINTS and "deployer" in classification["roles"] and not flags.get("fria_required"):
        error(f"a deployer of an Annex III {point} system must do a fundamental-rights impact assessment; "
              "set fria_required: true (AI Act Art. 27(1))")
    if point == "5(b)" and "financial-services" in entity.get("profiles", []) and not flags.get("consumer_credit_assessment"):
        error("an Annex III 5(b) agent at a financial entity assesses creditworthiness; set consumer_credit_assessment: true")
    if high_risk and not flags.get("personal_data"):
        warning("high-risk agent declares that it processes no personal data; check this")

    # --- Oversight and evidence retention -----------------------------------------------------
    if high_risk and "oversight" not in manifest:
        error("a high-risk agent needs an oversight section: who decides, in which application, what is recorded")
    if high_risk and config["logRetentionDays"] < MIN_HIGH_RISK_RETENTION_DAYS:
        error(f"{manifest['config']} keeps logs {config['logRetentionDays']} days; high-risk needs {MIN_HIGH_RISK_RETENTION_DAYS}+")
    if not high_risk and manifest["data"]["logging"] == "content-restricted":
        warning("content logging collects personal data; for an agent that is not high-risk, metadata is usually enough (C-DP-01)")
    if high_risk and manifest["definition"]["version_policy"] != "pinned":
        error("a high-risk agent must pin its endpoint to an approved version (version_policy: pinned)")

    # --- Definition ----------------------------------------------------------------------------
    definition = manifest["definition"]
    deployments = {d["name"] for d in config["modelDeployments"]}
    if definition["model"] not in deployments:
        error(f"model '{definition['model']}' is not a deployment in {manifest['config']}")
    instructions = inside(repo.root, definition["instructions_file"])
    if definition["instructions_file"] != f"agents/{manifest['name']}/instructions.md":
        error(f"instructions_file must be the agent's own: agents/{manifest['name']}/instructions.md")
    elif instructions is None or not instructions.is_file():
        error(f"instructions file {definition['instructions_file']} does not exist")
    allowed_types = {t["type"] for t in project["allowedTools"] if t["type"] != "mcp"}
    allowed_mcp = {t["serverUrl"] for t in project["allowedTools"] if t["type"] == "mcp"}
    policy = config["toolPolicy"]
    labels: set[str] = set()
    types_seen: set[str] = set()
    for tool in definition["tools"]:
        if tool["type"] != "mcp":
            if tool["type"] in types_seen:
                error(f"tool type '{tool['type']}' is listed twice")
            types_seen.add(tool["type"])
            if tool["type"] not in policy["approvedToolTypes"]:
                error(f"tool type '{tool['type']}' is not approved by the account's tool policy; saving the agent would fail")
        if tool["type"] == "mcp":
            if not any(fnmatchcase(tool["server_url"].lower(), p.lower()) for p in policy["approvedMcpEndpoints"]):
                error(f"MCP server {tool['server_url']} is not approved by the account's tool policy; saving the agent would fail")
            if not tool["writes"]:
                for name in tool["allowed_tools"]:
                    if name.lower().startswith(WRITE_VERBS):
                        warning(f"MCP tool '{name}' looks like it changes data, but writes is false; check it")
            if tool["server_url"] not in allowed_mcp:
                error(f"MCP server {tool['server_url']} is not in the project's tool controls; the runtime would block it")
            if tool["server_label"] in labels:
                error(f"MCP server_label '{tool['server_label']}' is used twice")
            labels.add(tool["server_label"])
            if tool["writes"] and tool["require_approval"] != "always":
                error(f"MCP tool '{tool['server_label']}' can change data, so require_approval must be 'always' (C-TOOL-01)")
            if tool["writes"] and high_risk and "oversight" in manifest:
                if not any(re.search(r"\bapprov(al|e|ed|es)\b", r.lower()) for r in manifest["oversight"]["records"]):
                    error("a high-risk agent with a write tool must record each approval (oversight.records)")
        elif tool["type"] not in allowed_types:
            error(f"tool type '{tool['type']}' is not in the project's tool controls; the runtime would block it")

    # --- Controls ------------------------------------------------------------------------------
    applicable = {c["id"] for c in applicable_controls(repo.controls, manifest, entity)}
    claimed = set(manifest["controls"])
    for cid in sorted(applicable - claimed):
        error(f"control {cid} applies to this agent but is missing from controls")
    for cid in sorted(claimed - applicable):
        error(f"control {cid} is listed but does not apply to this agent; remove it or fix the classification")
    planned = sorted(cid for cid in applicable & claimed if manifest["controls"][cid]["status"] != "implemented")
    if planned:
        warning(f"{len(planned)} of {len(applicable)} applicable controls are not fully implemented: {', '.join(planned)}")
    return findings
