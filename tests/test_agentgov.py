# SPDX-License-Identifier: Apache-2.0
"""Tests for agentgov: the example manifests pass, and each rule catches what it should."""

from __future__ import annotations

import copy
from datetime import date
from pathlib import Path

import pytest
import yaml

from agentgov.applicability import applicable_controls, binding_bases
from agentgov.checks import check_all
from agentgov.render import render_definition
from agentgov.report import render_report
from agentgov.repo import Repo, find_manifests, load_manifests

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 11, 23)


@pytest.fixture(scope="module")
def repo() -> Repo:
    return Repo.load(ROOT)


def example(name: str) -> dict:
    return yaml.safe_load((ROOT / "agents" / name / "manifest.yaml").read_text(encoding="utf-8"))


def run(repo: Repo, *manifests: dict) -> list[str]:
    """Check manifests as if they were stored in agents/<name>/manifest.yaml."""
    items = [(ROOT / "agents" / m.get("name", "x") / "manifest.yaml", m) for m in manifests]
    return [f"{f.level}: {f.message}" for f in check_all(repo, items, today=TODAY)]


def errors(findings: list[str]) -> list[str]:
    return [f for f in findings if f.startswith("error")]


def test_examples_pass(repo):
    manifests = load_manifests(find_manifests(ROOT))
    assert len(manifests) == 3
    found = check_all(repo, manifests, today=TODAY)
    assert [f for f in found if f.level == "error"] == []


@pytest.mark.parametrize("name, expected", [("agent-a-triage", 13), ("agent-b-cv", 18), ("agent-c-credit", 23)])
def test_controls_scale_with_risk(repo, name, expected):
    manifest = example(name)
    entity = repo.entities[manifest["entity"]]
    assert len(applicable_controls(repo.controls, manifest, entity)) == expected


def test_nis2_basis_dropped_for_bank(repo):
    manifest = example("agent-c-credit")
    entity = repo.entities[manifest["entity"]]
    control = next(c for c in repo.controls if c["id"] == "C-INC-01")
    refs = {(b["instrument"], b["ref"]) for b in binding_bases(control, manifest, entity)}
    assert ("NIS2", "Art. 23") not in refs
    assert ("DORA", "Arts. 17–19") in refs


def test_high_risk_only_basis_dropped_for_agent_a(repo):
    manifest = example("agent-a-triage")
    entity = repo.entities[manifest["entity"]]
    control = next(c for c in repo.controls if c["id"] == "C-TOOL-01")
    assert binding_bases(control, manifest, entity) == []


def test_schema_error(repo):
    m = example("agent-a-triage")
    del m["owner"]
    assert any("schema" in f and "owner" in f for f in run(repo, m))


def test_tool_not_in_project_controls(repo):
    m = example("agent-c-credit")
    m["definition"]["tools"].append({"type": "web_search"})
    found = run(repo, m)
    assert any("schema" in f for f in found) or any("web_search" in f for f in found)


def test_mcp_server_not_allowed(repo):
    m = example("agent-c-credit")
    m["definition"]["tools"][0]["server_url"] = "https://evil.example/mcp"
    assert any("not in the project's tool controls" in f for f in errors(run(repo, m)))


def test_write_tool_needs_approval(repo):
    m = example("agent-b-cv")
    m["definition"]["tools"][0]["require_approval"] = "never"
    assert any("require_approval must be 'always'" in f for f in errors(run(repo, m)))


def test_empty_allowed_tools_rejected(repo):
    m = example("agent-a-triage")
    m["definition"]["tools"][0]["allowed_tools"] = []
    assert any("schema" in f and "allowed_tools" in f for f in run(repo, m))


def test_risk_class_must_match_project(repo):
    m = example("agent-a-triage")
    m["classification"]["risk_class"] = "high-risk"
    found = errors(run(repo, m))
    assert any("differs from the project" in f for f in found)
    assert any("Annex III" in f for f in found)


def test_high_risk_needs_oversight_and_pinning(repo):
    m = example("agent-b-cv")
    del m["oversight"]
    m["definition"]["version_policy"] = "latest"
    found = errors(run(repo, m))
    assert any("oversight section" in f for f in found)
    assert any("pin its endpoint" in f for f in found)


def test_missing_and_extra_controls(repo):
    m = example("agent-a-triage")
    del m["controls"]["C-POL-01"]
    m["controls"]["C-HO-01"] = {"status": "planned", "evidence": "not needed"}
    found = errors(run(repo, m))
    assert any("C-POL-01 applies" in f for f in found)
    assert any("C-HO-01 is listed but does not apply" in f for f in found)


def test_flags_must_be_answered(repo):
    m = example("agent-a-triage")
    del m["classification"]["flags"]["personal_data"]
    assert any("must answer 'personal_data'" in f for f in errors(run(repo, m)))


def test_one_high_risk_agent_per_project(repo):
    first = example("agent-b-cv")
    second = copy.deepcopy(first)
    second["name"] = "agent-b-cv-copy"
    found = errors(run(repo, first, second))
    assert any("one project per high-risk agent" in f for f in found)


def test_model_must_be_deployed(repo):
    m = example("agent-c-credit")
    m["definition"]["model"] = "gpt-unknown"
    assert any("is not a deployment" in f for f in errors(run(repo, m)))


def test_stale_classification_warns(repo):
    m = example("agent-a-triage")
    m["classification"]["assessed"] = "2025-01-01"
    assert any(f.startswith("warning") and "older than" in f for f in run(repo, m))


def test_render_drops_governance_fields(repo):
    body = render_definition(repo, example("agent-b-cv"))
    mcp = body["definition"]["tools"][0]
    assert body["definition"]["kind"] == "prompt"
    assert "writes" not in mcp and mcp["require_approval"] == "always"


def test_report_lists_every_applicable_control(repo):
    m = example("agent-c-credit")
    text = render_report(repo, m, [], today=TODAY)
    assert text.count("| C-") == 23
    assert "Annex III 5(b)" in text


def test_basis_anchor_must_exist(repo):
    m = example("agent-a-triage")
    m["classification"]["basis"] = "docs/02-risk-classification.md#no-such-heading"
    assert any("heading that does not exist" in f for f in errors(run(repo, m)))


def test_fria_cannot_be_switched_off(repo):
    m = example("agent-c-credit")
    m["classification"]["flags"]["fria_required"] = False
    assert any("fundamental-rights impact assessment" in f for f in errors(run(repo, m)))


def test_credit_flag_cannot_be_switched_off(repo):
    m = example("agent-c-credit")
    m["classification"]["flags"]["consumer_credit_assessment"] = False
    assert any("consumer_credit_assessment: true" in f for f in errors(run(repo, m)))


def test_write_named_tool_marked_read_only_warns(repo):
    m = example("agent-b-cv")
    m["definition"]["tools"][0]["writes"] = False
    m["definition"]["tools"][0]["require_approval"] = "never"
    assert any(f.startswith("warning") and "save_screening_summary" in f for f in run(repo, m))


def test_instructions_must_stay_in_repo(repo):
    m = example("agent-a-triage")
    m["definition"]["instructions_file"] = "../../../etc/hostname"
    assert any("schema" in f and "instructions_file" in f for f in run(repo, m))


def test_basis_must_stay_in_repo(repo):
    m = example("agent-a-triage")
    m["classification"]["basis"] = "/etc/hostname"
    assert any("file in this repository" in f for f in errors(run(repo, m)))


def test_file_search_needs_vector_store(repo):
    m = example("agent-a-triage")
    m["definition"]["tools"].append({"type": "file_search"})
    assert any("schema" in f for f in run(repo, m))


def test_tool_type_must_match_account_policy(repo):
    m = example("agent-a-triage")
    m["definition"]["tools"].append({"type": "file_search", "vector_store_ids": ["vs_1"]})
    found = errors(run(repo, m))
    assert any("not approved by the account's tool policy" in f for f in found)


def test_content_logging_warns_for_low_risk(repo):
    m = example("agent-a-triage")
    m["data"]["logging"] = "content-restricted"
    assert any(f.startswith("warning") and "content logging" in f for f in run(repo, m))


def test_duplicate_yaml_keys_rejected(tmp_path):
    folder = tmp_path / "agents" / "x"
    folder.mkdir(parents=True)
    (folder / "manifest.yaml").write_text("name: a\nname: b\n", encoding="utf-8")
    with pytest.raises(yaml.YAMLError):
        load_manifests([folder / "manifest.yaml"])


def test_bases_follow_ai_act_role(repo):
    m = example("agent-c-credit")
    m["classification"]["roles"] = ["deployer"]
    entity = repo.entities[m["entity"]]
    inc = next(c for c in repo.controls if c["id"] == "C-INC-01")
    refs = {b["ref"] for b in binding_bases(inc, m, entity)}
    assert "Art. 73" not in refs and "Art. 26(5)" in refs


def test_art_6_3_bases_bind_only_the_exception(repo):
    cls = next(c for c in repo.controls if c["id"] == "C-CLS-01")
    high = example("agent-b-cv")
    entity = repo.entities[high["entity"]]
    assert binding_bases(cls, high, entity) == []
    exempt = example("agent-a-triage")
    exempt["classification"]["annex_iii"] = "4(a)"
    refs = {b["ref"] for b in binding_bases(cls, exempt, repo.entities[exempt["entity"]])}
    assert refs == {"Art. 6(3)–(4)", "Art. 49(2)"}
    assert any("Art. 6(3)" in f for f in run(repo, exempt) if f.startswith("warning"))


# --- Command line -------------------------------------------------------------------------------

def test_cli_check_passes_and_strict_fails_on_warnings(capsys):
    from agentgov.cli import main
    assert main(["--root", str(ROOT), "check"]) == 0
    assert main(["--root", str(ROOT), "check", "--strict"]) == 1
    assert "0 error(s)" in capsys.readouterr().out


def test_cli_check_fails_on_a_bad_manifest(tmp_path, capsys):
    from agentgov.cli import main
    m = example("agent-a-triage")
    m["definition"]["model"] = "not-deployed"
    path = tmp_path / "manifest.yaml"
    path.write_text(yaml.safe_dump(m), encoding="utf-8")
    assert main(["--root", str(ROOT), "check", str(path)]) == 1
    assert "model 'not-deployed' is not a deployment" in capsys.readouterr().out


def test_cli_report_writes_one_pack_per_agent(tmp_path):
    from agentgov.cli import main
    assert main(["--root", str(ROOT), "report", "--out", str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["agent-a-triage.md", "agent-b-cv.md", "agent-c-credit.md"]


def test_cli_outside_the_repository(tmp_path, capsys):
    from agentgov.cli import main
    assert main(["--root", str(tmp_path), "check"]) == 1
    assert "repository root" in capsys.readouterr().out


def test_unquoted_date_is_read_as_text(tmp_path):
    folder = tmp_path / "agents" / "x"
    folder.mkdir(parents=True)
    (folder / "manifest.yaml").write_text("assessed: 2026-11-23\n", encoding="utf-8")
    assert load_manifests([folder / "manifest.yaml"])[0][1]["assessed"] == "2026-11-23"


def test_report_marks_future_bases(repo):
    m = example("agent-c-credit")
    text = render_report(repo, m, [], today=TODAY)
    assert "(from 2027-12-02)" in text
    assert "(from 2027-12-02)" not in render_report(repo, m, [], today=date(2028, 1, 1))


# --- Platform configuration checker ---------------------------------------------------------------

def config_problems(tmp_path, change) -> list[str]:
    import importlib.util
    import json
    spec = importlib.util.spec_from_file_location("check_infra_config", ROOT / "tools" / "check_infra_config.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    config = json.loads((ROOT / "infra" / "config" / "musterbank.json").read_text(encoding="utf-8"))
    change(config)
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    schema = json.loads(module.SCHEMA.read_text(encoding="utf-8"))
    return module.check(path, schema, {"Musterbank AG", "Musterfirma AG"})


def test_config_example_is_valid(tmp_path):
    assert config_problems(tmp_path, lambda c: None) == []


def test_config_runtime_tool_must_be_approved_at_save_time(tmp_path):
    def change(c):
        c["toolPolicy"]["approvedMcpEndpoints"] = []
    assert any("tool" in p.lower() for p in config_problems(tmp_path, change))


def test_config_high_risk_needs_long_log_retention(tmp_path):
    def change(c):
        c["logRetentionDays"] = 90
    assert any("183" in p for p in config_problems(tmp_path, change))
