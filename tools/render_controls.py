# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: One source of truth: people read the page, machines read the YAML, and CI keeps them equal.
# ========================================================================================
"""Validate the control matrix and render it to docs/05-control-matrix.md.

Setup:
    pip install -r tools/requirements.txt

Usage:
    python tools/render_controls.py          # validate and write the Markdown file
    python tools/render_controls.py --check  # validate and fail if the file is out of date

Inputs: governance/controls.yaml (core), every profiles/*/controls.yaml file, and
governance/organisation.yaml (the legal entities and which profiles apply to them).
The control files are the single source of truth; never edit the rendered file by hand.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "governance" / "controls.yaml"
ORGANISATION = ROOT / "governance" / "organisation.yaml"
OUTPUT = ROOT / "docs" / "05-control-matrix.md"

REQUIRED = {
    "id": str, "title": str, "statement": str, "layer": str, "applies_to": dict,
    "legal_basis": list, "threats": list, "evidence": list, "implemented_by": list,
}
LAYERS = ["identity", "registry", "policy", "model-access", "tools-and-egress", "oversight", "evidence"]
RISK_CLASSES = ["any", "high-risk"]
ROLES = ["any", "provider", "deployer"]
ID_PATTERN = re.compile(r"^C-[A-Z]{2,4}-\d{2}$")
THREAT_PATTERN = re.compile(r"^ASI(0[1-9]|10)$")
BINDS = {None: None, "high-risk": "high-risk only", "annex-iii-exception": "Art. 6(3) exception only"}
WHEN_PATTERN = re.compile(r"^(always|nis2_measures_apply|profile:([a-z-]+))$")


def sources() -> list[Path]:
    """The core file first, then every profile file in name order."""
    return [CORE, *sorted((ROOT / "profiles").glob("*/controls.yaml"))]


def load() -> tuple[list[dict], dict]:
    files = []
    for path in sources():
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise SystemExit(f"{path.relative_to(ROOT)}: expected a mapping at the top level")
        data["_path"] = path.relative_to(ROOT).as_posix()
        files.append(data)
    organisation = yaml.safe_load(ORGANISATION.read_text(encoding="utf-8"))
    return files, organisation


def github_slug(heading: str) -> str:
    """Approximate GitHub's heading anchor: lowercase, drop punctuation, spaces to hyphens."""
    text = re.sub(r"[`*_\[\]()]", "", heading).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path: Path) -> dict[str, str]:
    """Map each heading anchor in a Markdown file to its heading text."""
    found: dict[str, str] = {}
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        match = None if in_fence else re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if match:
            base = github_slug(match.group(1))
            slug, n = base, 1
            while slug in found:
                slug, n = f"{base}-{n}", n + 1
            found[slug] = match.group(1)
    return found


def split_target(target: str) -> tuple[str, str]:
    path, _, anchor = target.partition("#")
    return path.removeprefix("./"), anchor


def validate_organisation(organisation: object, profiles: set[str]) -> list[str]:
    problems: list[str] = []
    entities = organisation.get("entities") if isinstance(organisation, dict) else None
    if not isinstance(entities, list) or not entities:
        return ["organisation.yaml: 'entities' must be a non-empty list"]
    for entity in entities:
        name = entity.get("name") if isinstance(entity, dict) else None
        if not isinstance(name, str):
            problems.append("organisation.yaml: every entity needs a name")
            continue
        for flag in ("financial_entity", "nis2_measures_apply"):
            if not isinstance(entity.get(flag), bool):
                problems.append(f"organisation.yaml: {name}: '{flag}' must be true or false")
        listed = entity.get("profiles")
        if not isinstance(listed, list) or "core" not in listed:
            problems.append(f"organisation.yaml: {name}: 'profiles' must be a list that includes core")
            continue
        for profile in listed:
            if profile != "core" and profile not in profiles:
                problems.append(f"organisation.yaml: {name}: unknown profile '{profile}'")
    return problems


def validate(files: list[dict], organisation: object) -> list[str]:
    """Return a list of problems; an empty list means the matrix is valid."""
    problems: list[str] = []
    profiles = {f.get("profile") for f in files if f.get("profile") != "core"}
    as_of = {f.get("as_of") for f in files}
    if len(as_of) != 1:
        problems.append(f"as_of differs between control files: {sorted(map(str, as_of))}")
    if files[0].get("profile") != "core":
        problems.append("governance/controls.yaml must declare profile: core")
    for data in files[1:]:
        expected = Path(data["_path"]).parent.name
        if data.get("profile") != expected:
            problems.append(f"{data['_path']}: profile must be '{expected}' (its folder name)")
    seen: set[str] = set()
    anchor_cache: dict[str, dict[str, str]] = {}
    for data in files:
        if not isinstance(data.get("controls"), list):
            problems.append(f"{data['_path']}: 'controls' must be a list")
            continue
        for control in data["controls"]:
            if not isinstance(control, dict):
                problems.append(f"{data['_path']}: every control must be a mapping")
                continue
            cid = str(control.get("id", "<missing id>"))
            for key, kind in REQUIRED.items():
                if not isinstance(control.get(key), kind):
                    problems.append(f"{cid}: field '{key}' is missing or not a {kind.__name__}")
            if not all(isinstance(control.get(k), kind) for k, kind in REQUIRED.items()):
                continue
            if not ID_PATTERN.match(cid):
                problems.append(f"{cid}: id must look like C-ABC-01")
            if cid in seen:
                problems.append(f"{cid}: duplicate id")
            seen.add(cid)
            if control["layer"] not in LAYERS:
                problems.append(f"{cid}: unknown layer '{control['layer']}'")
            applies = control["applies_to"]
            if applies.get("risk_class") not in RISK_CLASSES:
                problems.append(f"{cid}: risk_class must be one of {RISK_CLASSES}")
            if applies.get("role") not in ROLES:
                problems.append(f"{cid}: role must be one of {ROLES}")
            if "condition" in applies and not isinstance(applies["condition"], str):
                problems.append(f"{cid}: condition must be text")
            if ("condition" in applies) != ("flag" in applies):
                problems.append(f"{cid}: a condition needs a flag, and a flag needs a condition")
            if "flag" in applies and not re.match(r"^[a-z][a-z0-9_]*$", str(applies["flag"])):
                problems.append(f"{cid}: flag must be snake_case")
            for basis in control["legal_basis"]:
                if not isinstance(basis, dict) or not all(isinstance(basis.get(k), str) for k in ("instrument", "ref", "when")):
                    problems.append(f"{cid}: each legal_basis needs instrument, ref and when as text")
                    continue
                match = WHEN_PATTERN.match(basis["when"])
                if not match:
                    problems.append(f"{cid}: legal_basis 'when' must be always, nis2_measures_apply or profile:<name>")
                elif match.group(2) and match.group(2) not in profiles:
                    problems.append(f"{cid}: legal_basis refers to unknown profile '{match.group(2)}'")
                if basis.get("binds") not in BINDS:
                    problems.append(f"{cid}: legal_basis 'binds' must be one of {', '.join(sorted(BINDS))}")
                if "applies_from" in basis and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(basis["applies_from"])):
                    problems.append(f"{cid}: legal_basis 'applies_from' must be a quoted ISO date")
                if basis.get("role") not in (None, "provider", "deployer"):
                    problems.append(f"{cid}: legal_basis 'role' must be provider or deployer")
                if "note" in basis and not isinstance(basis["note"], str):
                    problems.append(f"{cid}: legal_basis note must be text")
            for key in ("threats", "evidence", "implemented_by"):
                if not all(isinstance(item, str) for item in control[key]):
                    problems.append(f"{cid}: every item in '{key}' must be text")
            if not isinstance(control.get("good_practice", []), list):
                problems.append(f"{cid}: good_practice must be a list")
            if not control["evidence"] or not control["implemented_by"]:
                problems.append(f"{cid}: evidence and implemented_by must not be empty")
            for threat in control["threats"]:
                if not THREAT_PATTERN.match(str(threat)):
                    problems.append(f"{cid}: unknown threat id '{threat}'")
            for target in control["implemented_by"]:
                path, anchor = split_target(str(target))
                if not (ROOT / path).is_file():
                    problems.append(f"{cid}: implemented_by path does not exist: {path}")
                    continue
                if anchor:
                    if path not in anchor_cache:
                        anchor_cache[path] = anchors(ROOT / path)
                    if anchor not in anchor_cache[path]:
                        problems.append(f"{cid}: no heading for anchor #{anchor} in {path}")
    problems += validate_organisation(organisation, profiles)
    return problems


def link(target: str) -> str:
    """Turn a repository path into a link relative to docs/, labelled with the heading if any."""
    path, anchor = split_target(target)
    rel = path.removeprefix("docs/") if path.startswith("docs/") else f"../{path}"
    label = path.rsplit("/", 1)[-1]
    if anchor:
        heading = anchors(ROOT / path).get(anchor, anchor)
        label = f"{label} › {heading}"
        rel += f"#{anchor}"
    return f"[{label}]({rel})"


def applies_text(applies: dict, profile: str) -> str:
    text = "All agents" if applies["risk_class"] == "any" else "High-risk agents"
    if applies["role"] != "any":
        text += f" ({applies['role']})"
    if profile != "core":
        text += f", {profile} profile"
    if applies.get("condition"):
        text += f"; {applies['condition']}"
    return text


def basis_text(basis: dict) -> str:
    when = basis["when"]
    suffix = ""
    if when == "nis2_measures_apply":
        suffix = " – where NIS2 measures apply"
    elif when.startswith("profile:"):
        suffix = f" – {when.split(':', 1)[1]} profile"
    qualifiers = [q for q in (BINDS.get(basis.get("binds")), basis.get("role"),
                              basis.get("applies_from") and f"from {basis['applies_from']}") if q]
    if qualifiers:
        suffix = f" ({', '.join(qualifiers)})" + suffix
    return f"{basis['instrument']} {basis['ref']}{suffix}"


def render(files: list[dict]) -> str:
    as_of = files[0]["as_of"]
    core = len(files[0]["controls"])
    total = sum(len(f["controls"]) for f in files)
    lines = [
        "<!-- SPDX-License-Identifier: CC-BY-4.0 -->",
        "<!-- Generated by tools/render_controls.py from governance/controls.yaml and profiles/*/controls.yaml. Do not edit by hand. -->",
        "",
        "# 5. Control matrix",
        "",
        "> **The number is not the point. Each control answers a real obligation or threat, and the list grows when we find a gap.**",
        ">",
        f"> **Regulatory as-of date: {as_of}.** Not legal advice. Generated from the control files; edit those, not this page.",
        "",
        f"{total} controls ({core} core, {total - core} in sector profiles) link obligations to evidence. Each control separates "
        "its **legal basis**, cited only where the article binds that case, from **good practice**, which motivates the control "
        "without binding it. Conditional bases apply only when [the organisation file](../governance/organisation.yaml) says so: "
        "NIS2 where its risk-management and reporting measures apply to the entity, and a profile where the entity uses it. "
        "A bank is in NIS2 scope, but for financial entities DORA replaces those NIS2 measures (NIS2 Art. 4, DORA Art. 1(2)). "
        "A date such as *from 2027-12-02* marks an article that binds only from then: for Annex III high-risk systems, the "
        "AI Act obligations apply from 2 December 2027 (Reg. (EU) 2026/1744).",
        "",
        "## Summary",
        "",
        "| ID | Control | Applies to | Legal basis | OWASP threats |",
        "| --- | --- | --- | --- | --- |",
    ]
    for data in files:
        for c in data["controls"]:
            bases = "; ".join(basis_text(b) for b in c["legal_basis"]) or "Good practice only"
            threats = ", ".join(c["threats"]) or "–"
            applies = applies_text(c["applies_to"], data["profile"])
            lines.append(f"| [{c['id']}](#{c['id'].lower()}) | {c['title']} | {applies} | {bases} | {threats} |")
    for data in files:
        heading = "Core controls" if data["profile"] == "core" else f"Profile: {data['profile']}"
        lines += ["", f"## {heading}"]
        for c in data["controls"]:
            lines += ["", f"### {c['id']}", "", f"**{c['title']}.** {c['statement']}", ""]
            lines.append(f"- **Applies to:** {applies_text(c['applies_to'], data['profile'])}")
            lines.append(f"- **Layer:** {c['layer']}")
            if c["legal_basis"]:
                lines.append("- **Legal basis:**")
                for b in c["legal_basis"]:
                    note = b.get("note", "").strip()
                    lines.append(f"  - {basis_text(b)}{': ' + note if note else ''}")
            else:
                lines.append("- **Legal basis:** none; good practice only")
            if c.get("good_practice"):
                lines.append(f"- **Good practice:** {'; '.join(g.strip() for g in c['good_practice'])}")
            if c["threats"]:
                lines.append(f"- **OWASP threats:** {', '.join(c['threats'])}")
            lines.append(f"- **Evidence:** {'; '.join(c['evidence'])}")
            lines.append(f"- **Designed in:** {', '.join(link(t) for t in c['implemented_by'])}")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    unknown = [a for a in argv if a != "--check"]
    if unknown:
        print(f"Unknown argument(s): {' '.join(unknown)}\n{__doc__}")
        return 2
    files, organisation = load()
    problems = validate(files, organisation)
    if problems:
        print("Control matrix is invalid:", *problems, sep="\n  ")
        return 1
    rendered = render(files)
    if "--check" in argv:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != rendered:
            print(f"{OUTPUT.relative_to(ROOT)} is out of date. Run: python tools/render_controls.py")
            return 1
        print("Control matrix is valid and the rendered page is up to date.")
        return 0
    OUTPUT.write_text(rendered, encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
