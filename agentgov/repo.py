# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: A typo must never switch off a control. Duplicate keys and unknown values stop the run.
# ========================================================================================
"""Load the repository's governance data: controls, organisation, platform configs, manifests."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Repo:
    root: Path
    controls: list[dict] = field(default_factory=list)
    as_of: str = ""
    entities: dict[str, dict] = field(default_factory=dict)
    configs: dict[str, dict] = field(default_factory=dict)
    manifest_schema: dict = field(default_factory=dict)

    @classmethod
    def load(cls, root: Path) -> "Repo":
        repo = cls(root=root.resolve())
        files = [root / "governance" / "controls.yaml", *sorted((root / "profiles").glob("*/controls.yaml"))]
        for path in files:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            repo.as_of = repo.as_of or str(data.get("as_of", ""))
            for control in data.get("controls", []):
                repo.controls.append({**control, "profile": data.get("profile", "core")})
        organisation = yaml.safe_load((root / "governance" / "organisation.yaml").read_text(encoding="utf-8"))
        repo.entities = {e["name"]: e for e in organisation.get("entities", [])}
        repo.manifest_schema = json.loads((root / "agents" / "schema.json").read_text(encoding="utf-8"))
        validate_controls(repo.controls)
        return repo

    def config(self, relative: str) -> dict | None:
        if relative not in self.configs:
            path = self.root / relative
            if not path.is_file():
                return None
            self.configs[relative] = json.loads(path.read_text(encoding="utf-8"))
        return self.configs[relative]


def validate_controls(controls: list[dict]) -> None:
    """Catch the typos that would silently change which controls or bases apply.

    tools/render_controls.py validates the control files fully; this is the subset agentgov relies on.
    """
    allowed = {
        "risk_class": {"any", "high-risk"},
        "role": {"any", "provider", "deployer"},
    }
    for control in controls:
        applies = control.get("applies_to", {})
        for key, values in allowed.items():
            if applies.get(key) not in values:
                raise ValueError(f"{control.get('id')}: applies_to.{key} must be one of {sorted(values)}")
        for basis in control.get("legal_basis", []):
            if basis.get("role") not in (None, "provider", "deployer"):
                raise ValueError(f"{control['id']}: legal_basis role must be provider or deployer")
            if basis.get("binds") not in (None, "high-risk", "annex-iii-exception"):
                raise ValueError(f"{control['id']}: legal_basis binds must be high-risk or annex-iii-exception")


class UniqueKeyLoader(yaml.SafeLoader):
    """A safe loader that rejects duplicate keys and keeps dates as text, as the schema expects."""

    def construct_mapping(self, node, deep=False):
        keys = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in keys:
                raise yaml.constructor.ConstructorError(None, None, f"duplicate key '{key}'", key_node.start_mark)
            keys.add(key)
        return super().construct_mapping(node, deep=deep)


# Without this, an unquoted date such as 2026-11-23 becomes a date object and fails the schema
# with a confusing message. The copy keeps yaml.SafeLoader itself unchanged.
UniqueKeyLoader.yaml_implicit_resolvers = {
    first: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def load_manifests(paths: list[Path]) -> list[tuple[Path, dict]]:
    manifests = []
    for path in paths:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader)  # noqa: S506 (safe loader)
        manifests.append((path, data if isinstance(data, dict) else {}))
    return manifests


def find_manifests(root: Path) -> list[Path]:
    return sorted((root / "agents").glob("*/manifest.yaml"))
