# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: Four verbs: check it, prove it (report), render it, ship it (deploy).
# ========================================================================================
"""Command line: agentgov check | report | render | deploy."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from agentgov.checks import check_all
from agentgov.render import render_definition
from agentgov.report import render_report
from agentgov.repo import Repo, find_manifests, load_manifests


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="agentgov", description="Governance checks and evidence packs for AI agents.")
    p.add_argument("--root", type=Path, default=Path("."), help="repository root (default: current directory)")
    sub = p.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="validate agent manifests; exit 1 on any error")
    check.add_argument("manifests", nargs="*", type=Path, help="manifest files (default: agents/*/manifest.yaml)")
    check.add_argument("--strict", action="store_true", help="treat warnings as errors")

    report = sub.add_parser("report", help="write an evidence pack per agent")
    report.add_argument("manifests", nargs="*", type=Path)
    report.add_argument("--out", type=Path, default=Path("reports"), help="output folder (default: reports)")

    render = sub.add_parser("render", help="print the Foundry agent definition for one manifest")
    render.add_argument("manifest", type=Path)

    deploy = sub.add_parser("deploy", help="create a new agent version in Foundry (CI agent pipeline only)")
    deploy.add_argument("manifest", type=Path)
    deploy.add_argument("--project-endpoint", required=True)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        repo = Repo.load(args.root)
    except FileNotFoundError as exc:
        print(f"error: {exc.filename} not found. Run agentgov from the repository root, or pass --root.")
        return 1
    except ValueError as exc:
        print(f"error: control files: {exc}")
        return 1

    if args.command in ("check", "report"):
        paths = [p.resolve() for p in args.manifests] or find_manifests(repo.root)
        if not paths:
            print("No agent manifests found.")
            return 1
        try:
            manifests = load_manifests(paths)
        except yaml.YAMLError as exc:
            print(f"error: cannot read manifest: {exc}")
            return 1
        findings = check_all(repo, manifests)
        errors = [f for f in findings if f.level == "error"]
        if args.command == "check":
            for f in findings:
                print(f)
            failed = errors or (args.strict and findings)
            print(f"{len(manifests)} manifest(s) checked: {len(errors)} error(s), {len(findings) - len(errors)} warning(s).")
            return 1 if failed else 0
        if errors:
            for f in errors:
                print(f)
            print("Fix the errors before building evidence packs.")
            return 1
        args.out.mkdir(parents=True, exist_ok=True)
        for _, manifest in manifests:
            target = args.out / f"{manifest['name']}.md"
            target.write_text(render_report(repo, manifest, findings), encoding="utf-8")
            print(f"Wrote {target}")
        return 0

    try:
        manifests = load_manifests([args.manifest.resolve()])
    except yaml.YAMLError as exc:
        print(f"error: cannot read manifest: {exc}")
        return 1
    findings = [f for f in check_all(repo, manifests) if f.level == "error"]
    if findings:
        for f in findings:
            print(f)
        return 1
    manifest = manifests[0][1]
    if args.command == "render":
        print(json.dumps(render_definition(repo, manifest), indent=2, ensure_ascii=False))
        return 0
    from agentgov.deploy import PINNING_WARNING, deploy

    version = deploy(repo, manifest, args.project_endpoint)
    print(f"Created {manifest['name']} version {version}.")
    if manifest["definition"]["version_policy"] == "pinned":
        print(f"Warning: {PINNING_WARNING}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
