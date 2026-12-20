# Research Skills Pack — Commander Brief

* **Owner:** Martin
* **Commander:** Muse
* **Repository:** https://github.com/liuyw0618/skill-test

Martin makes the final decisions on product direction, publication, pricing, and payments. Muse coordinates the four AI collaborators, resolves conflicts, reviews deliverables, maintains the validation ledger, and enforces the stop rule.

## Language rule

* Instructions to Claude must be written entirely in English.
* Instructions to ChatGPT/Codex, Gemini, and Grok may be written in English.
* **Every material uploaded to this GitHub repository must be in English**, including README files, Skills, documentation, examples, landing-page copy, research notes, launch drafts, test notes, commit messages, and pull-request descriptions.
* Chinese-language sources may be cited by link, but repository notes about them must be English summaries.
* Chinese launch copy may be drafted in chat, but it must not be committed to this repository.

## Objective

Validate, within seven days, whether researchers will pay for a Research and Mathematical Modelling Agent Skills Pack.

* Publish one free Skill with a real demonstration.
* Pre-sell the complete pack for **US$9.90**, with contents, delivery date, and refund terms stated clearly.
* **Success threshold:** 20 people leave contact details, or 5 people make real payments.
* If the threshold is not met, stop. Do not build a marketplace and do not keep adding features.
* Do not copy Skillry's content. Do not offer ghostwriting, AI-detection evasion, fabricated references, or any promise of paper acceptance.
* Do not publish the repository, connect real payments, collect real user data, or post publicly without Martin's explicit approval.

## First-release Skills

1. Six-axis paper review
2. LaTeX formula, notation, and theorem-numbering consistency check
3. MATLAB/Python simulation results to journal-ready figures and tables
4. Structured response to reviewers
5. Literature authenticity and source verification

## Repository structure

```text
skills/
examples/
docs/
landing/
tests/
research/
launch/
```

## Roles and ownership

|Collaborator|Responsibility|Repository deliverables|Out of scope|
|-|-|-|-|
|Claude|Product definition, Skill quality, academic-integrity boundaries|`skills/`, `docs/product-spec.md`, `docs/paid-pack.md`, `docs/academic-integrity.md`, `docs/acceptance-tests.md`|Landing-page implementation|
|ChatGPT / Codex|Repository engineering, installation, landing page, tests|Repository structure, `README.md`, installation guide, `landing/`, `tests/`|Changing product positioning|
|Gemini|User research, competitor research, demo, FAQ|`research/user-pain-points.md`, `research/competitors.md`, `research/risks.md`, `docs/demo-script.md`, `docs/faq.md`|Uploading unpublished manuscripts|
|Grok|X market signals and launch preparation|`research/x-signals.md`, `launch/x-posts.md`, `launch/objections.md`|Engagement manipulation, automated DMs, exaggerated revenue claims|
|Muse|Coordination, review, conflict resolution, validation ledger, stop rule|Review conclusions and final launch checklist|Publishing or taking payments for Martin|

## Git workflow

* Each collaborator works on a separate English-named branch and opens a pull request.
* Suggested branches:

  * `claude/product-spec`
  * `codex/repository-foundation`
  * `gemini/market-research`
  * `grok/x-launch`
* Do not commit directly to `main`.
* Do not overwrite another collaborator's files.
* If requirements conflict, stop and ask Muse to decide; Martin has final authority.
* Every commit message and pull-request description must be in English.
* Report the branch name, pull-request link, changed files, and test or evidence summary when finished.

## Claude — start here

Claude is the upstream quality owner. Before the other collaborators finalize their work, Claude must:

1. Read this brief and inspect the current repository.
2. Define each of the five Skills in `docs/product-spec.md`: user, inputs, outputs, workflow, failure modes, and acceptance tests.
3. Select the best Skill for the free public release and write the complete publishable Skill under `skills/`.
4. Define the US$9.90 paid pack in `docs/paid-pack.md`.
5. State academic-integrity boundaries in `docs/academic-integrity.md`.
6. Write testable acceptance criteria in `docs/acceptance-tests.md`.
7. List features that must not be built in the first release.
8. Open a pull request from `claude/product-spec` and report the link to Martin for Muse's review.

Quality comes before speed. No marketing filler. Every claim must be testable.

## Seven-day schedule

* **Day 1:** All four collaborators submit first pull requests. Muse decides positioning and the free Skill.
* **Day 2:** Claude finalizes the free Skill. Codex builds the repository foundation and landing page. Gemini and Grok deliver research, demo, and launch drafts.
* **Day 3:** Build the demonstration from public or explicitly approved examples. Muse reviews every deliverable.
* **Day 4:** Martin confirms price, refund terms, contact method, and launch accounts. Nothing is published or sold before this approval.
* **Day 5:** Publish the free Skill and pre-sale page with a real demonstration.
* **Day 6:** Collect questions and fix installation or documentation problems. Do not add features.
* **Day 7:** Continue only if the project reaches 20 contacts or 5 real payments. Otherwise stop.

## Acceptance standard

* Repository materials are entirely in English.
* A new user can install the free Skill from the documentation and reproduce the example.
* Demonstration inputs and outputs are real, not schematic results presented as evidence.
* Paid-pack contents, delivery date, and refund terms are explicit.
* No ghostwriting, AI-detection evasion, fabricated references, or acceptance guarantees.
* Revenue, user, and competitor claims include sources.
* The experiment does not displace Martin's graduation-paper work.

