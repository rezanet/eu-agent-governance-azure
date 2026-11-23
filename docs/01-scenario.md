<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# 1. Reference scenario

> **Regulatory as-of date: 23 November 2026.** Not legal advice. The organisations below are fictional.

The rest of this repository uses one fictional organisation and three AI agents. They were chosen so that each agent lands in a **different place** under the EU AI Act, which shows how controls scale with risk instead of being one-size-fits-all.

## The organisation

**Musterfirma Gruppe** is a fictional German group of companies with about 4,000 employees. One subsidiary, **Musterbank AG**, offers consumer credit and is supervised as a credit institution.

The group builds its AI agents **in-house** on Microsoft Foundry and puts them into service under its own name. That matters: under the AI Act, an organisation that develops an AI system and puts it into service under its own name is its **provider** ([Art. 3(3)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)), and an organisation that uses it under its authority is its **deployer** (Art. 3(4)). Musterfirma is **both** for every agent below. Many organisations assume they are "only a user"; if they built the agent, they usually are not. See [Risk classification, step 5](02-risk-classification.md#step-5-what-is-our-role).

## The three agents

| | A. Customer-enquiry triage | B. CV pre-screening | C. Credit pre-screening |
| --- | --- | --- | --- |
| **Owner** | Customer Service, Musterfirma Gruppe | Human Resources, Musterfirma Gruppe | Credit Risk, Musterbank AG |
| **Profile** | Core | Core | Financial services |
| **What it does** | Reads incoming customer emails and complaints, classifies them by topic and urgency, drafts a reply | Reads job applications, summarises each candidate against the role profile, flags strengths and gaps | Reads a loan applicant's documents (payslips, bank statements), summarises the financial position, flags issues |
| **Who acts on it** | A service agent edits and sends every reply | A recruiter decides who is invited to interview | A credit officer decides whether to grant the loan |
| **Tools it can call** | Read the CRM ticket; create a draft (no send) | Read the applicant record; write a summary | Read the application file; write a summary |
| **Personal data** | Yes: customers | Yes: applicants | Yes: applicants, including financial data |
| **Expected AI Act class** | Not high-risk | **High-risk** (Annex III, point 4(a)) | **High-risk** (Annex III, point 5(b)) |

The [classification guide](02-risk-classification.md) works through each agent step by step and explains these results.

## Why these three

- **Agent A** is the most common first agent in any organisation. It shows the light obligations that apply to almost every agent: AI literacy, transparency where people interact with the system directly, and GDPR.
- **Agent B** is high-risk in **every** sector, because recruitment is listed in Annex III. Any employer can learn from it, and it brings in German works-council rights.
- **Agent C** is the financial-services case. It adds the strictest overlay in this repository: a fundamental-rights impact assessment, the Consumer Credit Directive, and banking supervision.

All three agents are deliberately designed to **support** a human decision rather than take it. As the classification guide explains, that design choice does **not** by itself take B or C out of the high-risk category.

## What is fictional and what is not

- The organisations, agents, owners and figures are invented for illustration.
- The legal analysis refers to real law, cited to primary sources with an as-of date.
- The Azure services are real products; see the architecture documentation (Phase 3) for references.
