<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Contributing

Thank you for considering a contribution. This project is maintained on a best-effort basis by one person, so clear, small contributions are the most likely to be accepted.

> The repository is pre-release. Until v0.1.0 is tagged, issues are welcome but pull requests may be held.

## Ways to contribute

| You want to… | Do this |
| --- | --- |
| Report a control that is missing or wrong | Open a **Control gap** issue |
| Flag a change in regulation or guidance | Open a **Regulatory update** issue, with a link to the primary source |
| Tell us what happened when you deployed the IaC | Open a **Deployment report** issue (successes help too) |
| Report a defect in code, IaC or docs | Open a **Bug** issue |
| Propose a new sector profile | Open an issue first to agree the scope |

## Ground rules

1. **Primary sources.** Every regulatory statement must link to the primary source (EUR-Lex, the regulator's own site) with the date you checked it. Microsoft product statements must link to Microsoft Learn.
2. **Legal basis versus good practice.** Cite an article as a legal basis only when it actually binds the case described. Otherwise list it as good practice.
3. **Public material only.** Do not contribute anything derived from confidential or internal material of any organisation.
4. **Small and explainable.** Prefer plain, readable code and short documents.
5. **Licence headers.** Every new file starts with an SPDX header: `Apache-2.0` for code, IaC, policy, schemas and data; `CC-BY-4.0` for documentation.

## Developer Certificate of Origin

By contributing, you certify the [Developer Certificate of Origin 1.1](https://developercertificate.org/). Add a sign-off line to each commit:

```text
Signed-off-by: Your Name <you@example.com>
```

`git commit -s` adds it for you.

## Pull requests

- Keep each pull request to one topic.
- All CI checks must pass.
- Describe what changed and why, and link sources for any regulatory change.
