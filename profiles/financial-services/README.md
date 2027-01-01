<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Financial-services profile

> **A bank does not get a different framework. It gets the same core, plus four stricter controls.**
>
> **Regulatory as-of date: 23 November 2026.** Not legal advice.

This profile adds four controls to the [core control matrix](../../docs/05-control-matrix.md) for credit institutions and other financial entities. Use it together with the core, never instead of it.

## What the profile changes

| Topic | Core | With this profile |
| --- | --- | --- |
| Cybersecurity risk management and incident reporting | NIS2 Arts. 21 and 23, where they apply to the entity | **DORA**. Banks are in NIS2 scope, but DORA is a sector-specific act under NIS2 Art. 4 (DORA Art. 1(2)), so NIS2's measures and reporting give way to DORA. Other national NIS2 duties, such as registration, may remain |
| Agent inventory | Manifest and Entra inventory (C-REG-01) | Also an **ICT asset** under DORA Art. 8, and the model provider in the **register of information** under DORA Art. 28(3) (C-FS-01) |
| Incidents | GDPR breaches; AI Act serious incidents | Also classified and, if major, reported as **ICT-related incidents** under DORA Arts. 17–19 (C-FS-02) |
| Credit decisions | GDPR Art. 22 (C-ADM-01); high-risk classification and oversight | **Consumer Credit Directive** forbidden inputs and human-intervention rights, whatever the agent's AI Act class; **EBA** guidelines as supervisory good practice (C-FS-03) |
| Third-party contracts | GDPR processor terms (C-TP-01) | Also DORA pre-contract assessment and key contractual provisions, Arts. 28–30 (C-TP-01) |
| Management body | — | Responsible for ICT risk including AI agents, DORA Art. 5 (C-FS-02) |
| Continuity and exit | Good practice | Business continuity and tested recovery (DORA Art. 11), backup and restore (Art. 12), and an exit strategy where the agent supports a critical or important function (Art. 28(8)) (C-FS-04) |
| AI Act obligations | As provider and deployer | Some duties can be met through existing financial-services governance: Arts. 17(4), 18(3), 19(2), 26(5), 26(6) |

## Key references

- Regulation (EU) 2022/2554 (DORA): [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2022/2554/oj). Applies from 17 January 2025.
- Directive (EU) 2022/2555 (NIS2), Art. 4 on sector-specific acts: [EUR-Lex](https://eur-lex.europa.eu/eli/dir/2022/2555/oj).
- BaFin, *Orientierungshilfe zu IKT-Risiken beim Einsatz von KI in Finanzunternehmen*, 18 December 2025. Non-binding guidance that places AI systems within DORA ICT risk management, treating them as ICT assets across their lifecycle. Available from [BaFin](https://www.bafin.de/).
- EBA Guidelines on loan origination and monitoring (EBA/GL/2020/06), section 4.3.4, paragraphs 54–55, on automated models for creditworthiness assessment. Supervisory guidelines that competent authorities, including BaFin, apply on a comply-or-explain basis: [EBA](https://www.eba.europa.eu/regulation-and-policy/credit-risk/guidelines-on-loan-origination-and-monitoring).
- Directive (EU) 2023/2225 (Consumer Credit Directive), Art. 18: [EUR-Lex](https://eur-lex.europa.eu/eli/dir/2023/2225/oj). Applies from 20 November 2026; in Germany via §§ 505a–505b BGB.

## Adding another profile

Copy this folder, give the profile a name, add only the controls the sector needs on top of the core, and use `when: "profile:<name>"` in core controls whose legal basis changes for that sector. List the profile for the relevant entities in `governance/organisation.yaml`. The renderer finds every `profiles/*/controls.yaml` file; run `python tools/render_controls.py` to validate and render.
