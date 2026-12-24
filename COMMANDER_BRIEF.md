# Research Skills Pack — Commander Brief

- **Owner:** Martin
- **Commander:** Muse
- **Repository:** https://github.com/liuyw0618/skill-test
- **Status:** All five Skills are on `main`, free and MIT licensed (decision D16, 2026-12-22, merged in PR #7). CI runs the five offline test suites (215 tests as of PR #8) on push and pull request.

Martin makes the final decisions on product direction and publication. Muse coordinates the four AI collaborators, resolves conflicts, reviews deliverables, and maintains the validation ledger.

## Objective

Build a Research and Mathematical Modelling Agent Skills Pack that researchers actually install and use, and learn from real use whether it deserves further investment.

- All five Skills are free and MIT licensed. There is no price, pre-sale, payment, refund term, or delivery date, and none may be added without Martin's explicit decision.
- Distribution comes before monetisation: with a near-zero audience, charging would only add a barrier. Free release trades price for reach, installs, and feedback.
- **Success measures:** GitHub stars; saves or bookmarks of posts about the Skills (platform counters); real installs that a person reports (clone and download counts are recorded separately and are not called installs); issues and other real feedback.
- Do not copy Skillry's content. Do not offer ghostwriting, AI-detection evasion, fabricated references, or any promise of paper acceptance.
- Do not post publicly, collect real user data, or announce a launch without Martin's explicit approval. The repository is already public; that is not a launch announcement.

## The five Skills

1. Six-axis paper review (`skills/paper-review`)
2. LaTeX formula, notation, theorem-numbering, and citation-key consistency check (`skills/latex-consistency`)
3. Simulation-results audit to journal-ready figures and tables, Python audit pipeline only (`skills/simulation-figures`)
4. Structured response to reviewers, grammar-only edits (`skills/reviewer-response`)
5. Literature authenticity and source verification (`skills/source-verification`)

## Roles and ownership

| Collaborator | Responsibility | Repository deliverables | Out of scope |
|---|---|---|---|
| Claude | Product definition, Skill quality, academic-integrity boundaries | `skills/`, `docs/product-spec.md`, `docs/free-pack.md`, `docs/academic-integrity.md`, `docs/acceptance-tests.md` | Landing-page implementation |
| ChatGPT / Codex | Repository engineering, installation, tests, CI | Repository structure, `README.md`, installation guide, `tests/`, `.github/workflows/` | Changing product positioning |
| Gemini | User research, competitor research, demo, FAQ | `research/user-pain-points.md`, `research/competitors.md`, `research/risks.md`, `docs/demo-script.md`, `docs/faq.md` | Uploading unpublished manuscripts |
| Grok | X market signals and launch preparation | `research/x-signals.md`, `launch/x-posts.md`, `launch/objections.md` | Engagement manipulation, automated DMs, exaggerated revenue claims |
| Muse | Coordination, review, conflict resolution, validation ledger | Review conclusions and final launch checklist | Publishing or announcing for Martin |

Claude works only in the GitHub repository, never in a local folder.

## Current phase: agent and install tests

The Skills are written and CI-green. The three-family agent and install tests are done on the bundled examples (results below); real-manuscript and Windows PowerShell runs are still NOT RUN. Before any relaunch post:

1. Codex, Gemini, and Grok each install the five Skills as a new user, following only the README/INSTALL documentation, then invoke each Skill in a fresh session on its bundled example. (Done.)
2. Each reports only: what installed, what ran, where a new user gets stuck. No code changes in the test round.
3. Installation or documentation problems found are fixed first; no new features.
4. Only after all three families can install and run the Skills does Martin relaunch on X and Xiaohongshu as free and open source.

Results of step 1:

| Agent | Result |
|---|---|
| Codex | Passed on the bundled examples. |
| Antigravity | Passed on the bundled examples. |
| Grok | Explicit invocation matched the examples. Natural triggering (a plain request that does not name the Skill) **failed**. |

Still NOT RUN:

- any Skill on a real manuscript;
- the Windows PowerShell commands.

## Git workflow

- Each collaborator works on a separate English-named branch and opens a pull request.
- Do not commit directly to `main`. Martin merges.
- Do not overwrite another collaborator's files.
- If requirements conflict, stop and ask Muse to decide; Martin has final authority.
- Every commit message and pull-request description must be in English.
- Report the branch name, pull-request link, changed files, and test or evidence summary when finished. State NOT RUN items plainly; never report a test that was not run.

## Schedule from 2026-12-22

- **2026-12-22:** All-free rewrite merged (PR #7). Three-family agent/install test instructions prepared.
- **2026-12-23:** Codex, Gemini, and Grok run the agent/install tests; fix installation problems they surface.
- **2026-12-24:** Relaunch the complete pack on X (English post) and Xiaohongshu as free and open source, with a real demonstration, after Martin approves the posts.
- **2026-12-25:** Answer comments and issues; fix documentation. No new features.
- **2026-12-26:** Review stars, saves, installs, and feedback; choose the next distribution channel.
- **2026-12-27:** One-week review against the success measures above; Martin decides the next direction.

## Acceptance standard

- Repository materials are entirely in English.
- A new user can install each Skill from the documentation and reproduce its example.
- Demonstration inputs and outputs are real, not schematic results presented as evidence.
- Every Skill is MIT licensed, and no price, payment, or pre-order wording appears outside the D16 decision record.
- No ghostwriting, AI-detection evasion, fabricated references, or acceptance guarantees.
- Revenue, user, and competitor claims include sources.
- The experiment does not displace Martin's graduation-paper work.
