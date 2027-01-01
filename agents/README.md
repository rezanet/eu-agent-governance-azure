<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Agents and `agentgov`

> **Tooling enforces consistency. Honesty is enforced by review and accountability. No tool can stop someone misdescribing an agent, but this makes the claim visible and owned.**
>
> **As-of date: 2026-11-23.** Not legal advice. The agents are fictional examples; nothing here has been deployed.

Every agent has a **manifest**: one YAML file that says who owns the agent, how it is classified under the AI Act, what data and tools it uses, and the status of every control that applies to it. `agentgov` is a small Python tool that checks manifests in CI, builds an evidence pack per agent, and turns a manifest into the agent definition that Foundry needs.

The manifest is the **design-time record** in [layer 2 of the architecture](../docs/03-architecture.md#layer-2-registry-classification-and-change-control). A pull request fails if a manifest does not pass the check. The adopter's agent pipeline should deploy only from the main branch, after that check, so that what runs in Foundry matches what was reviewed.

## The example agents

| Agent | Entity | Risk class | Tools | Controls that apply |
| --- | --- | --- | --- | --- |
| [agent-a-triage](agent-a-triage/manifest.yaml) | Musterfirma AG | Not high-risk | CRM via MCP (read ticket, create draft, approval required) | 13 |
| [agent-b-cv](agent-b-cv/manifest.yaml) | Musterfirma AG | High-risk, Annex III 4(a) | Applicant tracking via MCP (read, save summary, approval required) | 18 |
| [agent-c-credit](agent-c-credit/manifest.yaml) | Musterbank AG | High-risk, Annex III 5(b) | Credit file and bureau via MCP (read only) | 23 |

The number of controls grows with risk: the same control matrix gives Agent A the baseline, adds provider, deployer, oversight and logging duties for Agent B, and adds the fundamental-rights impact assessment and the financial-services profile for Agent C. Each agent folder also holds its `instructions.md`, the instructions sent to the model.

## Install

```bash
pip install -e ".[test]"      # from the repository root
agentgov --help
```

## Commands

| Command | What it does |
| --- | --- |
| `agentgov check` | Validates every `agents/*/manifest.yaml`. Exits with an error if any manifest is wrong; prints warnings for controls not yet fully implemented. `--strict` turns warnings into errors. |
| `agentgov report --out reports` | Writes one evidence pack per agent, in Markdown. CI uploads them as a build artifact. |
| `agentgov render agents/<name>/manifest.yaml` | Prints the Foundry agent definition (model, instructions, tools) as JSON. Governance-only fields are left out. |
| `agentgov deploy <manifest> --project-endpoint <url>` | Creates a new agent version in Foundry with the Azure AI Projects SDK. For the adopter's agent pipeline only; needs `pip install -e ".[deploy]"`. Not run in this repository's CI, which has no Azure credentials. See the note on version pinning below. |

**Version pinning.** Foundry serves an agent's latest version by default. The first version of a new agent, and every version of an agent whose endpoint was never pinned, receives traffic as soon as it is created. For agents with `version_policy: pinned`, pin the endpoint to an approved version before users get access, and move the pin only after approval; `deploy` prints this reminder.

**Tools.** The examples reach business systems through MCP servers behind the tool gateway. A `file_search` tool must name its vector store (`vector_store_ids`, one per agent); without it, file search finds nothing. Microsoft also offers toolboxes, which bundle tools behind one MCP endpoint; a toolbox is described in a manifest as an MCP tool.

**Project connections.** An MCP tool can name a project connection (`project_connection_id`) for authentication. If the connection's target differs from `server_url`, Foundry calls the connection's target, so `check` would have approved one URL while the agent calls another. Keep the two identical, and check the connection targets after each deployment; the infrastructure code does not create these connections.

**Read-only means no side effects.** Agent C's `get_bureau_report` reads the bureau report already obtained for the application. A tool that starts a new bureau inquiry changes the applicant's credit record and must be marked `writes: true`, with approval.

## What `check` cannot catch

If someone describes a credit agent as a harmless one, and every field in the manifest agrees with that, the check passes. It compares the manifest with itself, the platform and the controls, not with reality. Three things close that gap: the classification reasoning that `classification.basis` points to, the agent's instructions and tools in the same folder for a reviewer to compare, and a named owner and sponsor who answer for the claim.

## What `check` verifies

| Rule | Why | Control |
| --- | --- | --- |
| The manifest matches the [schema](schema.json); MCP tools name a non-empty `allowed_tools` list | An empty list allows every tool on the server | C-TOOL-01 |
| Entity, platform configuration and project exist and belong together | The manifest must describe a real deployment target | C-REG-01 |
| The risk class matches the project's risk class in the platform configuration; high-risk agents name their Annex III point. An agent that names an Annex III point but is not high-risk claims the Art. 6(3) exception, and its provider gets a warning to document and register it | Classification and platform must agree; the exception carries its own duties | C-CLS-01 |
| No two high-risk agents share a project | One project per high-risk agent ([ADR-0002](../docs/adr/0002-per-agent-identity.md)) | C-ID-01 |
| Every tool is in the project's runtime tool controls | Otherwise Foundry blocks it at run time | C-TOOL-01 |
| A tool that writes data has `require_approval: always`, and for a high-risk agent the oversight section records each approval; a tool whose name suggests it writes (create, save, update, send…) but is marked `writes: false` gets a warning | A person approves every consequential action | C-TOOL-01, C-HO-01 |
| Every tool is also approved by the account's save-time tool policy | The two allow-lists must agree, or Foundry refuses to save the agent | C-TOOL-01, C-POL-01 |
| Classification flags fit the classification: a deployer of an Annex III 5(b) or 5(c) agent must answer `fria_required: true`; a 5(b) agent at a financial entity must answer `consumer_credit_assessment: true` | A required control cannot be switched off by answering a flag wrongly | C-FRA-01, C-FS-03 |
| The instructions file is the agent's own, inside the repository | Nothing outside the repository is sent to Foundry | C-REG-01 |
| An agent that is not high-risk and logs content gets a warning | Content logging collects personal data | C-DP-01 |
| A high-risk agent has an oversight section, pins its endpoint version, and logs are kept at least 183 days | Meaningful oversight; changes only after approval; AI Act Art. 26(6) | C-HO-01, C-REG-01, C-LOG-01 |
| The model is a deployment in the platform configuration | No unapproved models | C-MOD-01 |
| Every control that applies is listed, with a status and evidence; nothing else is listed | The control set follows from the classification, not from preference | All |
| The classification basis exists; the assessment date is not in the future; the classification is less than a year old (warning) | Classification is revisited | C-CLS-01 |
| A high-risk agent that declares no personal data gets a warning | Almost every high-risk use concerns people | C-DP-01 |
| No two manifests use the same agent name | Names identify agents in Foundry and in the evidence | C-REG-01 |

**Which controls apply** is worked out from the [control files](../governance/controls.yaml): a control's profile must be one the entity uses ([organisation file](../governance/organisation.yaml)), its risk class and AI Act role must match, and conditional controls apply when the manifest's `classification.flags` answer yes. For example, `fria_required: true` brings in the fundamental-rights impact assessment (C-FRA-01).

## What the evidence pack shows, and what it does not

The pack lists, per agent: the classification, owner and sponsor, tools, oversight design, and every applicable control with the legal bases that bind for this agent, its status and its evidence. NIS2 bases are dropped unless the organisation file says the NIS2 measures apply to the entity (for a financial entity, DORA applies instead); provider-only or deployer-only bases are dropped when the organisation does not hold that role; and high-risk-only bases are dropped for agents that are not high-risk. A date in brackets marks an article that binds only from then.

It is built from the **repository**. It does not query Azure. Live evidence, such as policy compliance state, sign-in logs, traces and approval records, is listed at the end of each pack with where to find it, for the auditor to attach.

## Honest status

The example manifests mark most controls as `partial` or `planned`, because the client applications, the gateway configuration, training and documentation do not exist in this repository. That is deliberate: a manifest that claims everything is implemented would be less useful than one that shows the gaps.

## Adding an agent

The [onboarding guide](../docs/09-onboarding-an-agent.md) walks through a fourth agent, with who does what and what the check reports. In short:

1. Classify the agent with the [classification guide](../docs/02-risk-classification.md).
2. Copy an example folder to `agents/<agent-name>/`, and edit the manifest and instructions. Add the project to your [platform configuration](../infra/README.md#the-configuration-contract), with its risk class and runtime tool list.
3. Run `agentgov check`. It tells you which controls are missing from `controls`; add each with its status and evidence.
4. Open a pull request, and have a second person review it.
5. After the merge, deploy the platform change, then the agent. For `version_policy: pinned`, an approver then points the endpoint at the new version ([Microsoft Learn](https://learn.microsoft.com/azure/foundry/agents/how-to/configure-agent#select-the-active-agent-version)) before users get access.

## Sources

Checked 2026-11-23: [Create a prompt agent](https://learn.microsoft.com/azure/foundry/agents/quickstarts/prompt-agent); [Connect agents to MCP servers](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/model-context-protocol); [Configure and share your agent](https://learn.microsoft.com/azure/foundry/agents/how-to/configure-agent); [Azure AI Projects client library for Python](https://learn.microsoft.com/python/api/overview/azure/ai-projects-readme).
