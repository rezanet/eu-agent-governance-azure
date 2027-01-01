# SPDX-License-Identifier: Apache-2.0
# ========================================================================================
# KEY IDEA: Controls are not picked by hand. They follow from what the agent is.
#           The conditions live in the YAML control files; this file only does the matching.
# ========================================================================================
"""Decide which controls, and which of their legal bases, apply to one agent."""

from __future__ import annotations


def entity_profiles(entity: dict) -> set[str]:
    return set(entity.get("profiles", ["core"]))


def control_applies(control: dict, manifest: dict, entity: dict) -> bool:
    """A control applies when its profile, risk class, role and condition flag all match."""
    if control["profile"] not in entity_profiles(entity):
        return False
    classification = manifest["classification"]
    applies = control["applies_to"]
    if applies["risk_class"] == "high-risk" and classification["risk_class"] != "high-risk":
        return False
    if applies["role"] != "any" and applies["role"] not in classification["roles"]:
        return False
    flag = applies.get("flag")
    if flag and not classification["flags"].get(flag, False):
        return False
    return True


def applicable_controls(controls: list[dict], manifest: dict, entity: dict) -> list[dict]:
    return [c for c in controls if control_applies(c, manifest, entity)]


def binding_bases(control: dict, manifest: dict, entity: dict) -> list[dict]:
    """Legal bases that bind for this agent, given the entity's flags and the agent's risk class."""
    classification = manifest["classification"]
    high_risk = classification["risk_class"] == "high-risk"
    exception = not high_risk and "annex_iii" in classification
    bases = []
    for basis in control.get("legal_basis", []):
        when = basis["when"]
        if when == "nis2_measures_apply" and not entity.get("nis2_measures_apply", False):
            continue
        if when.startswith("profile:") and when.split(":", 1)[1] not in entity_profiles(entity):
            continue
        if basis.get("binds") == "high-risk" and not high_risk:
            continue
        if basis.get("binds") == "annex-iii-exception" and not exception:
            continue
        if basis.get("role") and basis["role"] not in manifest["classification"]["roles"]:
            continue
        bases.append(basis)
    return bases


def required_flags(controls: list[dict]) -> set[str]:
    return {c["applies_to"]["flag"] for c in controls if c["applies_to"].get("flag")}
