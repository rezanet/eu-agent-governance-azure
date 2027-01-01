<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# 2. Risk classification for AI agents

> **"A person decides" does not, on its own, remove the high-risk label. And if you build the agent, you are its provider, not just its user.**
>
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
| 2 February 2025 | Prohibited practices (Art. 5); AI literacy (Art. 4). Since 27 July 2026, Art. 4 requires providers and deployers to take measures to support staff AI literacy: still binding, but an obligation of means rather than a guaranteed level | AI Act Art. 113; Reg. 2026/1744 |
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
| 4(b) | Decisions on terms of work relationships, promotion or termination; task allocation based on behaviour or traits; monitoring and evaluating workers' performance and behaviour | Any HR agent |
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

**Why this step decides most agent cases.** Agents that "only summarise and flag" look like condition (d), preparatory work. But summarising a person's application or finances *against criteria* and flagging issues is, in most cases, an evaluation of personal aspects. That is likely profiling, and the exception then falls away. This reading is not yet settled: the Commission's guidelines on Article 6 classification are still pending, so document your reasoning either way and revisit it when they are published.

**If you rely on an exception**, you remain under obligations: the provider must **document the assessment** before placing the system on the market or putting it into service, give it to authorities on request (Art. 6(4)), and **register the system** in the EU database, now through a simplified procedure introduced by Regulation 2026/1744 (Art. 49(2)).

## Step 5: What is our role?

| Role | Definition | Typical example |
| --- | --- | --- |
| **Provider** | Develops an AI system, or has it developed, and places it on the market or puts it into service **under its own name** (Art. 3(3)) | An organisation building its own agent on Foundry |
| **Deployer** | Uses an AI system **under its authority**, other than for personal use (Art. 3(4)) | An organisation using a vendor's agent |

An organisation that builds its own agent and uses it internally is usually **both**. Roles attach to **legal entities**, not to groups: if a group IT company builds an agent and a subsidiary uses it, the IT company is the provider and the subsidiary is a deployer only. Check roles per entity. A deployer can also **become** a provider of a high-risk system, for example by putting its name on it, substantially modifying it, or changing its purpose so that it becomes high-risk ([Art. 25(1)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)).

This matters because the heavy obligations for high-risk systems sit with the **provider**:

| Provider of a high-risk system | Deployer of a high-risk system |
| --- | --- |
| Risk management system (Art. 9) | Use according to instructions for use (Art. 26(1)); where you control the input data, keep it relevant and sufficiently representative (Art. 26(4)) |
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

[Article 50](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) applies regardless of risk class, from 2 August 2026. Two duties matter most for agents:

- **Direct interaction (Art. 50(1)).** *Providers* must design a system that interacts directly with people so that they are told so, unless it is obvious to a reasonably well-informed person. Staff who use an agent count, not only customers: for an internal tool that is clearly labelled as AI, the exception usually applies, but record why.
- **Marking generated content (Art. 50(2)).** *Providers* of systems that generate synthetic text, audio, images or video must mark the output in a machine-readable way, so it can be detected as AI-generated. The main exception is an assistive function for standard editing. Systems placed on the market before 2 August 2026 have until 2 December 2026.

Most agents generate text, and an organisation that builds its own agent is its provider, so assess Art. 50(2) for every agent. Marking may be supplied by the underlying model platform; if you rely on that, verify it rather than assume it.

## Step 7: Sector profile and other law

The AI Act sits beside other law; it does not replace it.

- **GDPR applies to every agent that processes personal data.** In particular: a lawful basis (Art. 6), a data-protection impact assessment where processing is likely to result in high risk (Art. 35), and the right not to be subject to a decision based **solely** on automated processing that significantly affects a person (Art. 22).
- **Employment law** for any agent used on staff or applicants. In Germany, see [the German employment notes](#german-employment-law-notes).
- **Sector rules.** See the [financial-services profile](#financial-services-profile).

## Meaningful human oversight

Two of the three agents "only support" a human decision. The law looks at whether that support is **real**:

- **AI Act Art. 14(4)(b)** requires high-risk systems to enable overseers to remain aware of **automation bias**: the tendency to over-rely on the system's output.
- **CJEU, Case C-634/21 (SCHUFA), 7 December 2023.** The Court held that a credit agency's score is itself an automated decision under GDPR Art. 22 where a lender **draws strongly** on it to decide ([OJ C/2024/913](https://eur-lex.europa.eu/eli/C/2024/913/oj/eng)). Agent C produces a summary, not a score, so the ruling applies only by analogy: the same risk arises if officers routinely follow its flags.
- **European data-protection guidance.** The guidelines on automated decision-making (WP251rev.01, endorsed by the European Data Protection Board) state that token human involvement does not take a decision outside Art. 22: the reviewer must have the authority and competence to change it.
- **CJEU, Case C-203/22 (Dun & Bradstreet Austria), 27 February 2025.** People affected by automated decisions are entitled to an explanation of the procedure and principles actually applied, not just the formula.

So the evidence must show more than "a person clicked approve". Good evidence includes:

- the reviewer's competence, training and **authority to override** (Art. 26(2));
- the reviewer can see the **underlying documents**, not only the agent's summary;
- **override rates** and time spent per review, monitored for signs of rubber-stamping;
- a documented route for the affected person to obtain human review and an explanation.

These are controls C-HO-01, C-LIT-01, C-ADM-01 (automated decisions) and C-DEP-01 (deployer duties) in the [control matrix](05-control-matrix.md).

## German employment law notes

For agents used on applicants or staff in Germany (Agent B):

- **Works council (Betriebsrat).** The employer must inform the works council when planning AI in work processes and consult it ([§ 90(1) no. 3 and (2) BetrVG](https://www.gesetze-im-internet.de/betrvg/__90.html)). The council has co-determination rights over technical systems able to monitor behaviour or performance ([§ 87(1) no. 6 BetrVG](https://www.gesetze-im-internet.de/betrvg/__87.html)), and over selection guidelines, explicitly including where AI is used to set them ([§ 95(2a) BetrVG](https://www.gesetze-im-internet.de/betrvg/__95.html)). It may bring in an expert to assess the AI ([§ 80(3) BetrVG](https://www.gesetze-im-internet.de/betrvg/__80.html)). For a system rolled out across several companies, the group or company works council may be competent instead (§§ 50, 58 BetrVG). In practice, no rollout without a works agreement.
- **Anti-discrimination.** The General Equal Treatment Act ([AGG](https://www.gesetze-im-internet.de/agg/)) applies to recruitment, which makes bias testing (AI Act Art. 10) a practical necessity, not only a provider formality. The Omnibus added a legal basis for processing special categories of personal data where strictly necessary to detect and correct bias (AI Act Art. 4a).
- **AI Act duties to people.** Inform workers' representatives and affected workers before use (Art. 26(7)), and inform applicants that a high-risk system is used in decisions about them (Art. 26(11)).

## Financial-services profile

For agents in credit institutions and other financial entities (Agent C):

- **Fundamental-rights impact assessment.** Deployers of Annex III 5(b) and 5(c) systems must carry one out before first use ([Art. 27](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)). This applies to private banks and insurers, not only to public bodies.
- **Consumer Credit Directive.** [Directive (EU) 2023/2225](https://eur-lex.europa.eu/eli/dir/2023/2225/oj) applies from **20 November 2026**. Germany implemented it by the *Gesetz zur Umsetzung der Richtlinie (EU) 2023/2225 über Verbraucherkreditverträge*, promulgated on 18 May 2026, mainly through §§ 505a–505b of the Civil Code (BGB) and amendments to the Federal Data Protection Act (BDSG). Two rules matter directly for agents:
  - **Human intervention.** Where the creditworthiness assessment involves automated processing of personal data, the consumer can obtain human intervention, comprising a clear explanation of the assessment, the right to express their view, and a **review** of the assessment and of the credit decision (Art. 18(8)).
  - **Forbidden inputs.** Special categories of personal data (GDPR Art. 9) and data from social networks must not be used in the assessment (Art. 18(3); § 505b(2) BGB). Bank statements often reveal such data, for example union dues, church tax or health payments, so an agent reading them needs input filtering.
- **Banking supervision.** Expectations for credit-decision models in the European Banking Authority's (EBA) Guidelines on loan origination and monitoring, ICT risk management under the Digital Operational Resilience Act (DORA), and the expectations of BaFin, Germany's financial supervisor, apply alongside the AI Act. The [control matrix](05-control-matrix.md) and the [financial-services profile](../profiles/financial-services/README.md) map them.
- **Governance carve-outs.** Financial institutions can meet some AI Act duties through existing financial-services governance: as providers, parts of the quality management system (Art. 17(4)) and keeping documentation and logs within their financial-services records (Arts. 18(3), 19(2)); as deployers, monitoring (Art. 26(5)) and log keeping (Art. 26(6)). These reliefs apply per legal entity: the provider relief only helps if the provider is itself the financial institution. Use them deliberately and document the mapping; they do not remove the duties.

## Worked examples

### Agent A: Customer-enquiry triage

| Step | Answer | Reasoning |
| --- | --- | --- |
| 1. AI system? | Yes | LLM-based agent that infers outputs |
| 2. Prohibited? | No | |
| 3. Listed high-risk use? | No | Customer service is not in Annex III |
| 4. Art. 6(3)? | Not needed | Not listed |
| 5. Role | Provider and deployer | Built in-house, used internally |
| 6. Transparency | Art. 50(1): staff only. Art. 50(2): assess | Customers do not interact with it directly; a human sends every reply. Staff do, and the agent is labelled as AI in the CRM, so the obviousness exception applies; record it. It generates whole replies, so as provider Musterfirma must mark them as AI-generated unless the standard-editing exception applies or the model platform's marking is verified |
| 7. Other law | GDPR | Customer personal data; DPIA screening |

**Result: not high-risk.** Main duties: AI literacy measures for staff (Art. 4), marking generated text (Art. 50(2)) unless an exception applies, GDPR, and good-practice controls (identity, tool limits, logging). Art. 50(1) would need a disclosure to customers if the agent ever answered them directly.

### Agent B: CV pre-screening

| Step | Answer | Reasoning |
| --- | --- | --- |
| 1. AI system? | Yes | |
| 2. Prohibited? | No | Text only; no emotion recognition. Adding video-interview emotion analysis would make it prohibited |
| 3. Listed high-risk use? | Yes | Annex III 4(a): analysing and filtering applications, evaluating candidates |
| 4. Art. 6(3)? | Likely not available | Evaluating candidates *is* the Annex III 4(a) use, so it is hard to call it preparatory to that use. Summarising candidates against a role profile and flagging gaps also evaluates personal aspects: likely profiling (GDPR Art. 4(4)). Reasoning documented |
| 5. Role | Provider and deployer | Built in-house and used by HR |
| 6. Transparency | Art. 50(1): recruiters interact with it; record the obviousness exception. Art. 50(2): assess the summaries. Separately, Art. 26(11): inform applicants | Art. 26(11) applies alongside Art. 50, not instead of it |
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
| 6. Transparency | Art. 50(1): credit officers interact with it; record the obviousness exception. Art. 50(2): assess the summaries. Separately, Art. 26(11) and Consumer Credit Directive information duties to applicants | Art. 26(11) applies alongside Art. 50, not instead of it |
| 7. Other law | GDPR Art. 22 and SCHUFA; Consumer Credit Directive Art. 18; EBA guidelines; DORA; BaFin | See financial-services profile |

**Result: high-risk, as provider and deployer, with the financial-services overlay.** Everything for Agent B, plus a fundamental-rights impact assessment (Art. 27), the consumer's right to human intervention and review (Consumer Credit Directive Art. 18(8)), filtering of forbidden input data (Art. 18(3)), and banking model-governance and ICT-risk rules. Because Musterbank AG builds Agent C itself, it can use the financial-institution reliefs as provider and deployer (Arts. 17(4), 18(3), 19(2), 26(5), 26(6)). The AI Act's own right to an explanation (Art. 86) applies only where other Union law gives no such right, so here the Consumer Credit Directive's explanation right is likely to take its place.

## Classifying your own agent

Record these answers for each agent. They go into the agent's [**manifest**](../agents/README.md), a short YAML file describing the agent, and `agentgov check` checks them automatically in CI.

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
- Directive (EU) 2023/2225 (Consumer Credit Directive): [EUR-Lex](https://eur-lex.europa.eu/eli/dir/2023/2225/oj). German implementing act promulgated 18 May 2026; §§ 505a–505b BGB.
- CJEU, Case C-634/21, *SCHUFA Holding (Scoring)*, judgment of 7 December 2023: [EUR-Lex, OJ C/2024/913](https://eur-lex.europa.eu/eli/C/2024/913/oj/eng).
- CJEU, Case C-203/22, *Dun & Bradstreet Austria*, judgment of 27 February 2025: [CURIA](https://curia.europa.eu/juris/liste.jsf?num=C-203/22).
- Article 29 Working Party, *Guidelines on Automated individual decision-making and Profiling*, WP251rev.01, endorsed by the EDPB.
- Betriebsverfassungsgesetz §§ [80](https://www.gesetze-im-internet.de/betrvg/__80.html), [87](https://www.gesetze-im-internet.de/betrvg/__87.html), [90](https://www.gesetze-im-internet.de/betrvg/__90.html), [95](https://www.gesetze-im-internet.de/betrvg/__95.html); Allgemeines Gleichbehandlungsgesetz: [gesetze-im-internet.de](https://www.gesetze-im-internet.de/agg/).
