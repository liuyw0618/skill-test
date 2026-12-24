# Free pack: Research and Mathematical Modelling Skills

- Status: 2026-12-22. Replaces `docs/paid-pack.md`, following Martin's
  decision D16 in [`product-spec.md`](product-spec.md) section 6.
- Owner of this document: Claude.

**All five Skills are free and open source under the MIT licence.** There
is no paid version, no price, no pre-order and no payment. Each Skill folder
contains its own `LICENSE` file (MIT, copyright (c) 2026 Martin), and its
`SKILL.md` declares `license: MIT`.

Monetisation is off the table until people actually use the Skills. For
now the goal is distribution and real user feedback (section 5).

## 1. What the pack is

Five Agent Skills that help researchers in quantitative and modelling
fields check and prepare their own manuscripts. Each Skill is a folder
under [`skills/`](../skills/) with a `SKILL.md` for the agent, a `README.md`
for people, bundled scripts, worked examples and an offline test suite.

It is for researchers who write in LaTeX and run MATLAB or Python
simulations, and who use an AI agent that supports Skills.

## 2. The five Skills

Status on 2026-12-22. A **tested sample** passes its offline tests on
synthetic fixtures but has not been run on real manuscripts or in agent
sessions. The NOT RUN items for each Skill are listed at the end of its
`README.md`, in [`acceptance-tests.md`](acceptance-tests.md) and in
[`agent-tests.md`](agent-tests.md) section 10.

| Skill | Folder | Status | Offline tests |
|---|---|---|---|
| S5 Source verification | [`source-verification`](../skills/source-verification/) | Built and tested, including a recorded live run against doi.org and Crossref. Agent-session tests (SV-10 to SV-13) NOT RUN. | 35 pass |
| S2 LaTeX consistency check | [`latex-consistency`](../skills/latex-consistency/) | Tested sample: labels, references, theorem counters, notation conflicts (as judgement) and citation keys, each with `file:line`, cross-checked against `pdflatex` and BibTeX on synthetic projects. Not yet run on real manuscripts or in agent sessions. Patch generation is not implemented. | 39 pass |
| S3 Simulation figures and tables | [`simulation-figures`](../skills/simulation-figures/) | Tested sample: one figure and one booktabs table built by script from synthetic data in `.csv`, `.npz` and `.mat` v7 and v7.3 (including files saved by MATLAB R2025a), with every table number recomputed by independent code. Not yet run on real simulation output or in agent sessions. **S3 is a Python audit pipeline only:** it reads MATLAB `.mat` files without MATLAB, and produces no MATLAB plotting templates and no MATLAB code (decision D12). | 45 pass |
| S1 Six-axis paper review | [`paper-review`](../skills/paper-review/) | Tested sample: a manuscript scanner and a review checker, run on a synthetic manuscript with 8 planted flaws and a clean control. Not yet run in agent sessions or on a real paper. The scanner reads LaTeX only. | 39 pass |
| S4 Structured response to reviewers | [`reviewer-response`](../skills/reviewer-response/) | Tested sample: splits reviews, builds a response matrix and letter draft from the author's change log, checks claimed changes against the diff and marks everything else `[AUTHOR INPUT NEEDED]`, run on synthetic reviews and a synthetic revision. Not yet run in agent sessions or on a public open-review record. | 57 pass |

Planned but NOT RUN: a worked example of S1 on a public, openly licensed
paper, and of S4 on a public open-peer-review record (see
[`agent-tests.md`](agent-tests.md) section 10.3).

The test counts are from the five suites in
`.github/workflows/offline-skills.yml`, run on 2026-12-23. They show that
the scripts behave as specified on small fixtures written together with
them. They do not measure accuracy on real manuscripts or real data.

## 3. Requirements and installation

- An AI agent that supports Agent Skills, for example Claude Code, or a
  Claude app with Skills and code execution enabled. The agent and any
  subscription it needs are not part of this project.
- Python 3.8 or later for the bundled scripts. S3 also needs NumPy,
  Matplotlib, SciPy (`.mat` v7), h5py (`.mat` v7.3) and pypdf. MATLAB is not
  required.
- Internet access to `doi.org` and `api.crossref.org` for S5. The other
  four Skills make no network requests.

[`INSTALL.md`](../INSTALL.md) at the repository root gives one command per
platform that installs all five Skills: Claude Code (`~/.claude/skills/`),
Codex (`~/.codex/skills/`), Antigravity (`.agents/skills/`) and the Claude
apps (zip upload), for macOS, Linux and Windows. Each Skill's `README.md`
also has an Install section for Claude Code (personal or one project) and
for the Claude apps (upload the zipped folder).

## 4. What the pack does not include

- Any human service: no manuscript review, editing, consulting or support
  calls.
- Any guarantee about review outcomes, acceptance or publication.
- Any hosted service. Everything runs in the user's own agent session.
- Skills beyond the five listed.

The academic-integrity boundaries in
[`academic-integrity.md`](academic-integrity.md) apply to all five Skills.

## 5. Feedback

Issues and feedback in this repository are how the project learns whether
the Skills are useful. Please report:

- installation problems and unclear documentation;
- wrong or missing findings, with a minimal example that contains no
  unpublished or confidential material;
- any output that crosses a boundary in
  [`academic-integrity.md`](academic-integrity.md) (label the issue
  `integrity`).

The success measures for this phase (GitHub stars, saves, real installs,
issues and feedback) and how they are counted are defined in
[`product-spec.md`](product-spec.md) section 7. The Skills contain no
analytics or telemetry; nothing is counted from inside them.

## 6. Announcements

No launch post, announcement or other external publication is made without
Martin's explicit approval.
