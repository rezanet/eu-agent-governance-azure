# SPDX-License-Identifier: Apache-2.0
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
        return repo

    def config(self, relative: str) -> dict | None:
        if relative not in self.configs:
            path = self.root / relative
            if not path.is_file():
                return None
            self.configs[relative] = json.loads(path.read_text(encoding="utf-8"))
        return self.configs[relative]


class UniqueKeyLoader(yaml.SafeLoader):
    """A safe loader that rejects duplicate keys instead of keeping the last one silently."""

    def construct_mapping(self, node, deep=False):
        keys = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in keys:
                raise yaml.constructor.ConstructorError(None, None, f"duplicate key '{key}'", key_node.start_mark)
            keys.add(key)
        return super().construct_mapping(node, deep=deep)


def load_manifests(paths: list[Path]) -> list[tuple[Path, dict]]:
    manifests = []
    for path in paths:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader)  # noqa: S506 (safe loader)
        manifests.append((path, data if isinstance(data, dict) else {}))
    return manifests


def find_manifests(root: Path) -> list[Path]:
    return sorted((root / "agents").glob("*/manifest.yaml"))
