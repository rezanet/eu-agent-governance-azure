<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# 2. Risk classification for AI agents

> **Regulatory as-of date: 23 November 2026.** Reflects Regulation (EU) 2024/1689 (the AI Act) as amended by Regulation (EU) 2026/1744 (the "Digital Omnibus on AI"). **Not legal advice.** Use this guide to structure your analysis and your conversation with counsel, not to replace it.

Before you design controls for an agent, you need to know three things: **which obligations apply**, **to whom** they apply, and **from when**. This guide answers those in seven steps and records the result, which later feeds the agent's manifest.

## The seven steps at a glance

```mermaid
flowchart TD
    S1{"1. Is it an AI system?"} -->|No| OUT1["Outside the AI Act.<br>GDPR and other law still apply."]
    S1 -->|Yes| S2{"2. Prohibited practice?"}
    S2 -->|Yes| STOP["Stop. Do not build or use it."]
    S2 -->|No| S3{"3. Listed high-risk use?<br>Annex III, or Annex I safety component"}
    S3 -->|No| NHR["Not high-risk"]
    S3 -->|Yes| S4{"4. Does an Art. 6(3)<br>exception apply?"}
    S4 -->|"Yes, and no profiling"| DOC["Not high-risk, but document the<br>assessment and register it"]
    S4 -->|"No, or it profiles people"| HR["High-risk"]
    NHR --> S5
    DOC --> S5
    HR --> S5
    S5["5. What is our role?<br>Provider, deployer, or both"] --> S6["6. Transparency duties<br>Art. 50"]
    S6 --> S7["7. Sector profile and other law<br>GDPR, employment, financial services"]
    S7 --> REC["Classification record"]
```

## Key dates

| From | What applies | Source |
| --- | --- | --- |
| 2 February 2025 | Prohibited practices (Art. 5); AI literacy (Art. 4, softened from 27 July 2026) | AI Act Art. 113; Reg. 2026/1744 |
| 2 August 2025 | Obligations for general-purpose AI model providers | AI Act Art. 113 |
| 2 August 2026 | Transparency obligations (Art. 50) | AI Act Art. 113 |
| 2 December 2026 | New prohibited practices added by the Omnibus; end of the Art. 50(2) marking grace period for systems already on the market | Reg. 2026/1744 |
| **2 December 2027** | **High-risk obligations for Annex III systems** (the ones in this guide) | Reg. 2026/1744 |
| 2 August 2028 | High-risk obligations for AI in products under Annex I | Reg. 2026/1744 |

The postponement is planning time, not a reason to wait: a high-risk system needs documentation, testing and oversight designed in, and that takes longer than a year to do well.

## Step 1: Is it an AI system?

An "AI system" is a machine-based system that operates with some autonomy and **infers** from its input how to generate outputs such as predictions, content, recommendations or decisions ([Art. 3(1)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)). An agent built on a large language model meets this definition. A fixed rules engine usually does not.

## Step 2: Is it a prohibited practice?

[Article 5](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) bans a short list of practices outright. The one most relevant to agents in a workplace is **emotion recognition in the workplace and in education** (Art. 5(1)(f)), except for medical or safety reasons. For example, an agent that analyses candidates' facial expressions or voice in video interviews to infer emotions is prohibited, not merely high-risk.

## Step 3: Is it a listed high-risk use?

A system is high-risk if it is a safety component of a product covered by [Annex I](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) (Art. 6(1)), or if its intended purpose is listed in **Annex III** (Art. 6(2)). Annex III uses that commonly involve agents:

| Annex III point | Use | Relevant here |
| --- | --- | --- |
| 4(a) | Recruitment and selection: targeting job ads, analysing and filtering applications, evaluating candidates | Agent B |
| 4(b) | Decisions on promotion, termination, task allocation based on behaviour or traits; monitoring and evaluating workers | Any HR agent |
| 5(b) | Evaluating the creditworthiness of natural persons or establishing their credit score (fraud detection excepted) | Agent C |
| 5(c) | Risk assessment and pricing for natural persons in life and health insurance | Insurers |

What counts is the **intended purpose**, as the provider defines it. Calling an agent an "assistant" does not change what it is used for.

## Step 4: Does an Article 6(3) exception apply?

An Annex III system is **not** high-risk if it does not pose a significant risk of harm, including by not materially influencing the outcome of decision-making ([Art. 6(3)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)). That is the case where one of these conditions is met:

- (a) it performs a **narrow procedural task**;
- (b) it **improves the result** of a previously completed human activity;
- (c) it **detects decision-making patterns** or deviations, without replacing or influencing a completed human assessment without proper human review;
- (d) it performs a **preparatory task** to an assessment relevant to an Annex III use.

**The override:** an Annex III system is **always** high-risk where it performs **profiling of natural persons**. Profiling has the GDPR meaning: automated processing of personal data to evaluate personal aspects such as work performance, economic situation, reliability or behaviour ([GDPR Art. 4(4)](https://eur-lex.europa.eu/eli/reg/2016/679/oj)).

**Why this step decides most agent cases.** Agents that "only summarise and flag" look like condition (d), preparatory work. But summarising a person's application or finances *against criteria* and flagging issues is, in most cases, an evaluation of personal aspects. That is likely profiling, and the exception then falls away. Document your reasoning either way.

**If you rely on an exception**, you remain under obligations: the provider must **document the assessment** before placing the system on the market or putting it into service, give it to authorities on request (Art. 6(4)), and **register the system** in the EU database, now through a simplified procedure introduced by Regulation 2026/1744 (Art. 49(2)).

## Step 5: What is our role?

| Role | Definition | Typical example |
| --- | --- | --- |
| **Provider** | Develops an AI system, or has it developed, and places it on the market or puts it into service **under its own name** (Art. 3(3)) | An organisation building its own agent on Foundry |
| **Deployer** | Uses an AI system **under its authority**, other than for personal use (Art. 3(4)) | An organisation using a vendor's agent |

An organisation that builds its own agent and uses it internally is usually **both**. A deployer can also **become** a provider of a high-risk system, for example by putting its name on it, substantially modifying it, or changing its purpose so that it becomes high-risk ([Art. 25(1)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)).

This matters because the heavy obligations for high-risk systems sit with the **provider**:

| Provider of a high-risk system | Deployer of a high-risk system |
| --- | --- |
| Risk management system (Art. 9) | Use according to instructions for use (Art. 26(1)) |
| Data governance, including bias examination (Art. 10) | Human oversight by competent, trained people with authority (Art. 26(2)) |
| Technical documentation, Annex IV (Art. 11) | Monitor operation; report risks and serious incidents (Art. 26(5)) |
| Automatic logging capability (Art. 12) and keeping logs (Art. 19) | Keep logs for at least six months (Art. 26(6)) |
| Instructions for use (Art. 13) | Inform workers' representatives and affected workers before use at work (Art. 26(7)) |
| Human oversight by design (Art. 14); accuracy, robustness, cybersecurity (Art. 15) | Inform people that a high-risk system is used in decisions about them (Art. 26(11)) |
| Quality management system (Art. 17) | Fundamental-rights impact assessment, for certain deployers (Art. 27) |
| Conformity assessment (Art. 43), EU declaration and CE marking | Give affected persons an explanation on request (Art. 86) |
| Registration in the EU database (Art. 49) | |
| Post-market monitoring (Art. 72); serious-incident reporting (Art. 73) | |

**Financial institutions** meet some of these through existing governance rules under EU financial-services law: the quality management system in part (Art. 17(4)), deployer monitoring (Art. 26(5)) and log keeping (Art. 26(6)). The [financial-services profile](#financial-services-profile) explains this.

## Step 6: Transparency duties

[Article 50](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) applies regardless of risk class, from 2 August 2026. For agents, the main duty is that people **interacting directly** with an AI system must be told so, unless it is obvious. Agent A drafts replies that a human sends, so customers do not interact with it directly; if it ever answered customers itself, this duty would apply.

## Step 7: Sector profile and other law

The AI Act sits beside other law; it does not replace it.

- **GDPR applies to every agent that processes personal data.** In particular: a lawful basis (Art. 6), a data-protection impact assessment where processing is likely to result in high risk (Art. 35), and the right not to be subject to a decision based **solely** on automated processing that significantly affects a person (Art. 22).
- **Employment law** for any agent used on staff or applicants. In Germany, see [the German employment notes](#german-employment-law-notes).
- **Sector rules.** See the [financial-services profile](#financial-services-profile).

## Meaningful human oversight

Two of the three agents "only support" a human decision. The law looks at whether that support is **real**:

- **AI Act Art. 14(4)(b)** requires high-risk systems to enable overseers to remain aware of **automation bias**: the tendency to over-rely on the system's output.
- **CJEU, Case C-634/21 (SCHUFA), 7 December 2023.** The Court held that generating a credit score can itself be an automated decision under GDPR Art. 22 where a third party **draws strongly** on it to decide. A human signature on the final decision does not, by itself, make the process "not solely automated" ([judgment summary, OJ C/2024/913](https://eur-lex.europa.eu/eli/C/2024/913/oj/eng)).

So the evidence must show more than "a person clicked approve". Good evidence includes:

- the reviewer's competence, training and **authority to override** (Art. 26(2));
- the reviewer can see the **underlying documents**, not only the agent's summary;
- **override rates** and time spent per review, monitored for signs of rubber-stamping;
- a documented route for the affected person to obtain human review and an explanation.

These become controls in the control matrix (Phase 4).

## German employment law notes

For agents used on applicants or staff in Germany (Agent B):

- **Works council (Betriebsrat).** The employer must inform and consult it when planning AI in work processes ([§ 90(1) no. 3 BetrVG](https://www.gesetze-im-internet.de/betrvg/__90.html)). It has co-determination rights over technical systems able to monitor behaviour or performance ([§ 87(1) no. 6 BetrVG](https://www.gesetze-im-internet.de/betrvg/__87.html)), and over selection guidelines, explicitly including where AI is used to set them ([§ 95(2a) BetrVG](https://www.gesetze-im-internet.de/betrvg/__95.html)). In practice, no rollout without a works agreement.
- **Anti-discrimination.** The General Equal Treatment Act ([AGG](https://www.gesetze-im-internet.de/agg/)) applies to recruitment, which makes bias testing (AI Act Art. 10) a practical necessity, not only a provider formality.
- **AI Act duties to people.** Inform workers' representatives and affected workers before use (Art. 26(7)), and inform applicants that a high-risk system is used in decisions about them (Art. 26(11)).

## Financial-services profile

For agents in credit institutions and other financial entities (Agent C):

- **Fundamental-rights impact assessment.** Deployers of Annex III 5(b) and 5(c) systems must carry one out before first use ([Art. 27](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)). This applies to private banks and insurers, not only to public bodies.
- **Consumer Credit Directive.** [Directive (EU) 2023/2225](https://eur-lex.europa.eu/eli/dir/2023/2225/oj) applies from **20 November 2026**, and Germany's implementing law is in force from that date. Where a creditworthiness assessment involves automated processing of personal data, the consumer can request and obtain **human intervention**, an explanation, and to express their view (Art. 18).
- **Banking supervision.** Model governance expectations for credit decisions (EBA Guidelines on loan origination and monitoring), ICT risk management under DORA, and BaFin's supervisory expectations apply alongside the AI Act. The control matrix maps them in Phase 4.
- **Governance carve-outs.** Arts. 17(4), 26(5) and 26(6) let financial institutions meet some AI Act duties through existing financial-services governance. Use these deliberately and document the mapping; they do not remove the duties.

## Worked examples

### Agent A: Customer-enquiry triage

| Step | Answer | Reasoning |
| --- | --- | --- |
| 1. AI system? | Yes | LLM-based agent that infers outputs |
| 2. Prohibited? | No | |
| 3. Listed high-risk use? | No | Customer service is not in Annex III |
| 4. Art. 6(3)? | Not needed | Not listed |
| 5. Role | Provider and deployer | Built in-house, used internally |
| 6. Transparency | Not triggered now | Customers do not interact with it directly; a human sends every reply |
| 7. Other law | GDPR | Customer personal data; DPIA screening |

**Result: not high-risk.** Main duties: AI literacy measures for staff (Art. 4), GDPR, and good-practice controls (identity, tool limits, logging). Art. 50 would apply if the agent ever answered customers directly.

### Agent B: CV pre-screening

| Step | Answer | Reasoning |
| --- | --- | --- |
| 1. AI system? | Yes | |
| 2. Prohibited? | No | Text only; no emotion recognition. Adding video-interview emotion analysis would make it prohibited |
| 3. Listed high-risk use? | Yes | Annex III 4(a): analysing and filtering applications, evaluating candidates |
| 4. Art. 6(3)? | Likely not available | Summarising candidates against a role profile and flagging gaps evaluates personal aspects: likely profiling (GDPR Art. 4(4)). Reasoning documented |
| 5. Role | Provider and deployer | Built in-house and used by HR |
| 6. Transparency | Covered by Art. 26(11) duty to inform applicants | |
| 7. Other law | GDPR Arts. 22 and 35; BetrVG; AGG | See German employment notes |

**Result: high-risk, as provider and deployer.** Provider duties (Arts. 9–17, 43, 49, 72–73), deployer duties (Art. 26, including works-council information and informing applicants), explanation on request (Art. 86). No fundamental-rights impact assessment is required: Musterfirma is a private employer, and 4(a) is not among the Art. 27 categories.

### Agent C: Credit pre-screening

| Step | Answer | Reasoning |
| --- | --- | --- |
| 1. AI system? | Yes | |
| 2. Prohibited? | No | |
| 3. Listed high-risk use? | Yes | Annex III 5(b): evaluating creditworthiness of natural persons; not fraud detection |
| 4. Art. 6(3)? | Likely not available | The "preparatory task" argument (d) is weak: summarising finances and flagging issues evaluates the applicant's economic situation, which is likely profiling. Reasoning documented |
| 5. Role | Provider and deployer | Built in-house by Musterbank |
| 6. Transparency | Covered by Art. 26(11) and Consumer Credit Directive information duties | |
| 7. Other law | GDPR Art. 22 and SCHUFA; Consumer Credit Directive Art. 18; EBA guidelines; DORA; BaFin | See financial-services profile |

**Result: high-risk, as provider and deployer, with the financial-services overlay.** Everything for Agent B, plus a fundamental-rights impact assessment (Art. 27), the consumer's right to human intervention (Consumer Credit Directive Art. 18), and banking model-governance and ICT-risk rules. Some AI Act duties can be met through existing financial-services governance (Arts. 17(4), 26(5), 26(6)).

## Classifying your own agent

Record these answers for each agent. From Phase 6, they go into the agent's manifest and are checked automatically.

1. Intended purpose, in one sentence, as you would tell a regulator.
2. Is it an AI system? Any prohibited practice?
3. Annex III or Annex I listing, with the point number, or "none".
4. If listed: does an Art. 6(3) condition apply, and does the system profile natural persons? Attach the reasoning.
5. Your role: provider, deployer, or both. Could Art. 25 make you a provider later?
6. Art. 50 transparency: does anyone interact with it directly?
7. Other law: GDPR basis and DPIA; employment law; sector rules.
8. Resulting risk class, the date it was decided, and who decided it.

Revisit the record whenever the agent's purpose, tools, data or users change.

## Sources

Checked on 23 November 2026. Article numbers refer to the AI Act as amended unless stated.

- Regulation (EU) 2024/1689 (AI Act): [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj). A readable article-by-article version: [AI Act Explorer](https://artificialintelligenceact.eu/ai-act-explorer/).
- Regulation (EU) 2026/1744 (Digital Omnibus on AI), published 24 July 2026, in force 27 July 2026: [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2026/1744/oj).
- Regulation (EU) 2016/679 (GDPR): [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj).
- Directive (EU) 2023/2225 (Consumer Credit Directive): [EUR-Lex](https://eur-lex.europa.eu/eli/dir/2023/2225/oj).
- CJEU, Case C-634/21, *SCHUFA Holding (Scoring)*, judgment of 7 December 2023: [EUR-Lex, OJ C/2024/913](https://eur-lex.europa.eu/eli/C/2024/913/oj/eng).
- Betriebsverfassungsgesetz §§ [87](https://www.gesetze-im-internet.de/betrvg/__87.html), [90](https://www.gesetze-im-internet.de/betrvg/__90.html), [95](https://www.gesetze-im-internet.de/betrvg/__95.html); Allgemeines Gleichbehandlungsgesetz: [gesetze-im-internet.de](https://www.gesetze-im-internet.de/agg/).
