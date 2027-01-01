<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Onboarding a new agent

> **A new agent is a pull request, not a portal click.**
>
> **As-of date: 2027-01-01.** Not legal advice. The organisations and agents are fictional. The `agentgov` results below come from a trial run of this example; nothing was deployed.

This page shows how one more agent joins a platform that is already running. To set up the platform itself, start with the [adoption guide](07-adoption-guide.md).

**The example.** The group runs three agents. Musterbank AG wants a second one of its own: **Agent D** reads questions from existing loan customers, such as "when is my next payment due?", and drafts a reply. A member of staff edits and sends it.

## The steps

```mermaid
flowchart LR
    S1["1 · Classify"] --> S2["2 · Describe<br>manifest + project"]
    S2 --> S3["3 · Check<br>pull request"]
    S3 --> S4["4 · Review<br>and merge"]
    S4 --> S5["5 · Deploy<br>and pin"]
    S5 --> S6["6 · Open<br>to users"]
    S6 -.->|"purpose, tools,<br>data or users change"| S1
```

| Step | What happens | Who | Proof it leaves |
| --- | --- | --- | --- |
| **1. Classify** | Work through the [seven steps](02-risk-classification.md#the-seven-steps-at-a-glance): risk class, AI Act role, flags. Start the data-protection screening | Business owner, with the DPO and legal | Written reasoning that the manifest points to |
| **2. Describe** | Copy the closest example folder to `agents/<agent-name>/` and edit the manifest and instructions. Add a project with its risk class and one approved tool server to the entity's [configuration file](../infra/README.md#the-configuration-contract) | Agent developer and platform team | Manifest, instructions and configuration in one pull request |
| **3. Check** | CI runs `agentgov check`. It works out which controls apply and fails until each has a status | Automatic | Check result and evidence pack |
| **4. Review** | Compare the manifest with the instructions and tools: does the agent do what it claims? Decide which gaps must close before go-live | Second reviewer; security, risk and legal through the architecture working group | Approval on the pull request, and go-live conditions |
| **5. Deploy** | Deploy the platform change first, then the agent. Grant its new identity only the access it needs. Pin the approved version | Platform team, through the pipeline | Agent identity, role assignments, pinned version |
| **6. Open** | Train the staff, close the go-live conditions, then give users access | Business owner | Training record, updated control statuses |

Classify first: the configuration file and the manifest both need the risk class, and the check fails if they disagree.

## What the check said about Agent D

| Attempt | Result |
| --- | --- |
| Manifest copied from Agent A, no project in the configuration | **Error:** the project is not in `musterbank.json` |
| Project added | **Error:** three controls apply but are missing: C-FS-01, C-FS-02 and C-FS-04 |
| The three controls added as `planned` | **Passes**, with a warning that lists every control not yet fully implemented |
| Approval switched off on the tool that saves drafts | **Error:** a tool that can change data needs `require_approval: always` |

**The same kind of agent, a different company, more controls.** Agent A does a similar job at the parent company and has 13 controls. Agent D has 16, because a bank must also cover DORA: the register of information, the ICT risk framework, and continuity and exit. Nobody chose those three; they follow from the entity.

## When Agent D would become high-risk

Agent D is not high-risk because it only answers questions about loans that already exist. If someone later asks it to judge whether a customer can afford a new loan, its purpose has changed: it would evaluate creditworthiness, which is listed in Annex III, point 5(b). Go back to step 1 **before** the change, not after.

The check cannot notice this by itself. It catches a manifest that contradicts itself, not one that is out of date ([what `check` cannot catch](../agents/README.md#what-check-cannot-catch)). That is why step 4 compares the instructions with the claim, and why every agent has a named owner.

## What this repository does, and what you add

- **Included:** the classification guide, the manifests, the configuration file, the checks and the evidence pack.
- **Yours to add:** the deployment pipeline, a rule that requires a second reviewer, access reviews, and the working group's approval. This repository runs the checks on every pull request but does not deploy agents.
