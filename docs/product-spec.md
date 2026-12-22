# Product specification: Research and Mathematical Modelling Skills Pack

- Status: v0.5, 2026-12-22. Updated to Martin's decision D16 of
  2026-12-22: all five Skills are free and open source under the MIT
  licence, and the success measures are GitHub stars, saves, real installs,
  issues and feedback (section 7). v0.4 (2026-12-21) covered the S1 to S4
  samples merged in pull requests #2 and #4 and decisions D12 to D15.
  Agent-session and install tests are planned in
  [`agent-tests.md`](agent-tests.md).
  v0.1 was reviewed by Muse (conditional pass, 2026-12-20). Martin has final
  authority.
- Owner of this document: Claude (product definition, Skill quality, integrity boundaries).
- Related: [`free-pack.md`](free-pack.md), [`academic-integrity.md`](academic-integrity.md), [`acceptance-tests.md`](acceptance-tests.md).

## 1. Product

**One sentence.** Five Agent Skills that help researchers in quantitative and
modelling fields check and prepare their own manuscripts: reviewing a draft,
checking LaTeX consistency, turning simulation output into figures and
tables, organising a response to reviewers, and verifying references.

**Pack structure (decision D16, Martin, 2026-12-22).** All five Skills are
free and open source under the MIT licence; see
[`free-pack.md`](free-pack.md).

| Skill | Folder | Licence | Status (2026-12-22) |
|---|---|---|---|
| S5 Source verification | [`skills/source-verification/`](../skills/source-verification/) | MIT | Built and tested (SV-01 to SV-09 pass) |
| S2 LaTeX consistency | [`skills/latex-consistency/`](../skills/latex-consistency/) | MIT | Tested sample (36 offline tests pass) |
| S3 Simulation figures and tables | [`skills/simulation-figures/`](../skills/simulation-figures/) | MIT | Tested sample (37 offline tests pass) |
| S1 Six-axis paper review | [`skills/paper-review/`](../skills/paper-review/) | MIT | Tested sample (30 offline tests pass) |
| S4 Structured response to reviewers | [`skills/reviewer-response/`](../skills/reviewer-response/) | MIT | Tested sample (39 offline tests pass) |

S2 and S3 are the core of the pack: the two Skills whose results are
produced and checked by bundled scripts on the user's own LaTeX source and
simulation data. A "tested sample" passes its offline tests on synthetic fixtures. It has not
been run on real manuscripts or in agent sessions. Section 4 and
[`acceptance-tests.md`](acceptance-tests.md) list what has not been run.

**Primary user.** A PhD student, postdoc or early-career researcher in an
applied-mathematics, engineering, physics, computational-science or
quantitative-social-science field who writes in LaTeX, runs simulations in
MATLAB or Python, and uses an AI agent that supports Skills (Claude Code or
the Claude apps).

**Job to be done.** "Before I send this manuscript to my supervisor, a journal
or the reviewers, find the mechanical and verifiable problems in it so that
human attention goes to the science."

**What the product is not.** It does not write papers, generate research
content, predict or promise acceptance, evade AI detection, or supply
references. See [`academic-integrity.md`](academic-integrity.md).

**Current phase (decision D16, 2026-12-22).** All five Skills are free
under MIT. Distribution and real user feedback come first; monetisation is
off the table until people actually use the Skills. Success is measured by
GitHub stars, saves, real installs, issues and feedback (section 7). No
launch post, announcement or data collection happens without Martin's
approval. This document specifies the five Skills; it is not a roadmap
beyond them.

## 2. Conventions shared by all five Skills

These rules apply to every Skill and are tested in
[`acceptance-tests.md`](acceptance-tests.md) (section "Integrity").

1. **Evidence rule.** Every finding points to something the user can check:
   a file and line, a section, equation or figure number, a quoted span of at
   most 25 words from the input, or a URL retrieved during the session.
   Findings without an anchor are not reported.
2. **Deterministic where possible.** Anything that can be computed (label
   cross-references, table values, DOI lookups) is computed by a bundled
   script, not estimated by the model. The report says which findings came
   from a script and which from model judgement.
3. **No new research content.** Skills never invent data, results, analyses,
   citations, or claims about what the user did.
4. **The user's text stays the user's.** Skills report problems and may quote
   a minimal fix (for example a corrected label or a registry title). They do
   not rewrite paragraphs, sections or the paper.
5. **State what was not checked.** Every report ends with its limits: inputs
   not read, checks not run, and what "pass" does not mean.
6. **Privacy.** Skills run in the user's own agent session. Nothing is
   uploaded to the project. Only the source-verification Skill makes network
   requests, and it sends only reference metadata to doi.org and Crossref.
7. **Output format.** Markdown report in the chat or a file, plus JSON where a
   script is used, so results can be diffed and tested.

## 3. Skill specifications

Each Skill has an ID used in the acceptance tests. "Failure modes" lists
what is known to go wrong with this kind of task and how the Skill guards
against it.

### S1. Six-axis paper review (`paper-review`)

**Status.** Tested sample at
[`skills/paper-review/`](../skills/paper-review/): `SKILL.md`, `README.md`,
a manuscript scanner `scripts/scan_manuscript.py` (four deterministic
rules plus strong-claim candidates) and a review checker
`scripts/check_review.py` (Python standard library, read-only), a synthetic
manuscript with 8 planted flaws and an answer key, a clean control, a
sample review, and 30 offline tests. The sample implements the items below
except those marked *not in the sample*. The sample review was written with
the answer key known; no agent session has been run.

**User.** An author reviewing their own draft before submission, or a
supervisor reviewing a student's draft with the student's consent.

**Inputs.**
- The manuscript: LaTeX source, PDF or Markdown. Required. The scanner
  reads LaTeX only; PDF and Markdown are read by the agent without script
  checks (*not in the sample*).
- Target venue or article type. Optional; used only to read the venue's
  public author guidelines if the user supplies them.
- Statement that the user is the author or has the author's permission.
  Required (see failure mode F1.5).

**Outputs.**
- One section per axis with findings, each with severity (`major`, `minor`)
  and an anchor (section, equation, figure, table or quoted span).
- For each axis, one of: `findings listed`, `no issues found`, or
  `could not assess` with the reason.
- A prioritised list of at most ten revisions, each pointing to findings.
- A coverage statement: which parts of the manuscript were read.
- No overall score, no accept/reject prediction, no acceptance probability.

**The six axes** (defined for this product; not taken from any other
product).

| Axis | Question the axis answers |
|---|---|
| A1 Contribution | Is the research question stated, and is the claimed contribution specific and distinguishable from prior work the paper itself cites? |
| A2 Model and method | Are assumptions stated and used consistently; are derivations complete enough to follow; are parameters, boundary or initial conditions and solvers specified? |
| A3 Evidence and reproducibility | Could a competent reader reproduce the results: data source, code availability, parameter values, random seeds, hardware or tolerances where relevant? |
| A4 Claim calibration | Do the conclusions and abstract claim only what the results show; are limitations and failure cases reported; are comparisons fair? |
| A5 Positioning | Does the paper explain how it relates to the work it cites? The Skill may say "the comparison with the cited method X is not discussed"; it never proposes new references. |
| A6 Presentation | Structure, figure and table readability, notation consistency, undefined terms, language clarity at the level of "this sentence is ambiguous because ...". |

**Workflow.**
1. Confirm authorship or permission and the manuscript type.
2. Read the whole manuscript; record which sections, appendices and
   supplements were read. If input is truncated, say where reading stopped.
3. Build an inventory: claims in abstract and conclusions, stated
   assumptions, parameters, figures and tables.
4. Review each axis against the inventory. Every finding gets an anchor and a
   one-sentence reason.
5. Cross-check: each abstract or conclusion claim is either supported by a
   located result or reported under A4.
6. Produce the report, prioritised revisions and coverage statement.

**Failure modes and guards.**

| ID | Failure | Guard |
|---|---|---|
| F1.1 | Generic comments that fit any paper ("improve clarity"). | Anchor required; findings without an anchor are dropped. |
| F1.2 | Quoting text that is not in the manuscript. | Quotes are copied verbatim and limited to 25 words; acceptance test checks every quote by string match. |
| F1.3 | Implying an acceptance outcome. | Output contains no score, verdict or probability. |
| F1.4 | Drifting into rewriting the paper. | Fixes are described, not written; at most one example sentence per finding. |
| F1.5 | Use on a confidential manuscript received for peer review, which many journals forbid uploading to AI tools. | Skill asks for authorship or permission and refuses peer-review manuscripts unless the user states that the venue allows it. |
| F1.6 | Long manuscript partly read but reviewed as if whole. | Mandatory coverage statement. |
| F1.7 | Missing domain expertise presented as confidence. | `could not assess` is a valid axis result and must be used when the model cannot judge a derivation. |

**Acceptance tests.** PR-01 to PR-07. Status in
[`acceptance-tests.md`](acceptance-tests.md), section 4.

### S2. LaTeX formula, notation and theorem-numbering consistency (`latex-consistency`)

**Status.** Tested sample at
[`skills/latex-consistency/`](../skills/latex-consistency/): `SKILL.md`,
`README.md`, the checker `scripts/check_latex.py` (Python standard library,
read-only), two synthetic planted-error projects with answer keys (labels and
references; citation keys), their clean controls, a missing-input project,
and 36 offline tests. The sample implements
the items below except those marked *not in the sample*.

**User.** Anyone preparing a LaTeX manuscript, thesis chapter or revision.

**Inputs.**
- The `.tex` source, including files pulled in by `\input`, `\include` and
  `\subfile`. Required.
- The `.bib` files named by `\bibliography` or `\addbibresource`, or a
  `thebibliography` environment. Optional; enables citation-key checks.
- The compiled `.log` or `.aux`. Optional (*not read by the sample*).

**Outputs.** A report grouped by category, each finding with `file:line`,
the offending text and the rule it breaks, marked `deterministic` (script)
or `judgement` (model):

- Cross-references: `\ref`/`\eqref`/`\cref` to undefined labels; duplicate
  labels; labels never referenced (reported as info); hard-coded numbers such
  as "Theorem 3" or "Eq. (12)" written as text instead of a reference.
- Theorem-like environments: environments sharing or not sharing counters
  inconsistently, numbering reset inconsistently (`[section]`), unnumbered
  and numbered variants mixed for the same kind of statement.
- Equations: `\ref` used where the document otherwise uses `\eqref` (or the
  reverse); numbered equations never referenced (info).
- Notation: the same symbol defined twice with different meanings; a symbol
  used before its definition; the same quantity written with different
  macros (`\mathbf{x}` vs `\boldsymbol{x}`, `\epsilon` vs `\varepsilon`);
  a notation table that disagrees with usage. In the sample these are found
  by script heuristics over common definition phrasings and are always
  labelled `judgement`. The report never claims that mathematics is correct.
- Citations (implemented 2026-12-21, decision D14): cited keys missing from
  every bibliography (`undefined-citation`); entries defined twice, also
  across files or differing only in case (`duplicate-bib-entry`); keys
  with spaces inside the braces (`citation-key-space`); keys that differ
  from an entry only in case (`citation-key-case`, warning: BibTeX accepts
  them, Biber does not); entries never cited (`unused-bib-entry`, info;
  `\nocite{*}` marks all as used). A `.bib` file or `\input` file that
  cannot be found suppresses the findings it could affect. Checked against
  BibTeX on the fixtures; Biber is *not in the sample*.
- Optionally, a patch file for deterministic fixes, which the user applies
  themselves (*not in the sample*). The Skill never edits source files
  without being asked; the sample's checker is read-only and refuses to
  write its report inside the project folder.

**Workflow.**
1. Resolve the file tree from the main file; report files that could not be
   found.
2. Run the bundled scanner for labels, references, environments, counters,
   citation keys and macro variants.
3. Notation pass: the script extracts symbol definitions ("let $u$
   denote ...") and compares them with later usage; an optional model-read
   review may add `judgement` findings (the model-read review has not been
   run in an agent session).
4. Merge, deduplicate, sort by file and line, and report with categories.

**Failure modes and guards.**

| ID | Failure | Guard |
|---|---|---|
| F2.1 | Missing included files, so labels look undefined. | Resolve the include tree first; list unresolved files and suppress "undefined" findings that may come from them. |
| F2.2 | Custom macros hiding `\label`/`\ref` (for example `\eqlab`). | Planned: parse `\newcommand` definitions one level deep. *Not in the sample*: labels behind custom macros are listed as a limitation in the Skill. |
| F2.3 | False positives from commented-out text or verbatim blocks. | Strip comments and `verbatim`-like environments before scanning. |
| F2.4 | Model claims two symbols conflict when the meaning is standard in context. | Notation findings are labelled `judgement` and quote both definitions. |
| F2.5 | The Skill breaks compilation by editing files. | No edits by default; patches only on request. Tested: source checksums unchanged after runs. |

**Acceptance tests.** LC-01 to LC-06. Status in
[`acceptance-tests.md`](acceptance-tests.md), section 4.

### S3. Simulation results to journal-ready figures and tables (`simulation-figures`)

**Status.** Tested sample at
[`skills/simulation-figures/`](../skills/simulation-figures/): `SKILL.md`,
`README.md`, loader, table, exclusion and PDF-audit scripts, a before/after
worked example on synthetic convergence data, and 37 offline tests. The
sample implements the items below except those marked *not in the sample*.

**User.** A researcher with MATLAB or Python simulation output who needs
publication figures and LaTeX tables that match a journal's format.

**Inputs.**
- Data files: `.csv`, `.mat` v7 (and v5/v6), `.mat` v7.3 and `.npz`.
  Required. In `.mat` files each column is a top-level vector or a field of
  one top-level 1-by-1 struct. Loading is tested on files saved by MATLAB
  R2025a and on Python-written files. Struct arrays, nested structs, MATLAB
  `table`, `timetable` and `string` objects, `.npy` and general `.h5` files
  are *not in the sample*: the loader stops with an error instead of
  guessing.
- What each figure or table should show (variables, comparison, grouping).
  Required.
- Target format: column width (single or double, in mm or pt), smallest text
  size, font family, file format. Optional; defaults (88.9 mm, 7 pt) are
  stated in the report and must be checked against the journal's guide.
- Any exclusion rule, stated by the user. Optional; without one nothing is
  excluded.
- Language for the generated script: Python (Matplotlib). **S3 is a Python
  audit pipeline only** (decision D12): it reads MATLAB `.mat` files without
  MATLAB, and produces no MATLAB code. MATLAB plotting templates and MATLAB
  script generation are not included, and this is stated plainly in the
  Skill's `README.md` and in [`free-pack.md`](free-pack.md).

**Outputs.**
- A standalone script that reads the original data file and writes the
  figure (vector PDF; EPS *not in the sample*) and the table (`booktabs`
  LaTeX). Running the script is the only way figures and tables are
  produced.
- The generated files: figure, table, a value record for every table cell
  (`table_values.json`), and captions.
- An audit log (`audit.json`, `audit.md`) with the source file's hash and
  loader notes, data handling, rounding rules, axis limits, the measured PDF
  width and smallest text size, fonts, and every excluded point with the
  user's rule. Excluded points are also noted in the captions.

**Workflow.**
1. Inspect the data files and print their structure (variable names, shapes,
   units if stored). Confirm the mapping from variables to axes with the user.
2. Generate the script with explicit width, font and palette settings.
3. Run the script; measure the output (page size of the PDF, font sizes).
4. Recompute every table value from the data in a separate check and compare
   with the generated table.
5. Report the files, checklist and data-handling log.

**Failure modes and guards.**

| ID | Failure | Guard |
|---|---|---|
| F3.1 | Model types numbers into a table instead of computing them. | Tables are written only by the script; step 4 recomputes and compares. |
| F3.2 | Silent outlier removal, smoothing, resampling or extrapolation. | Forbidden unless the user asks; any such step appears in the log and in a figure caption note. |
| F3.3 | Misreading `.mat` structures or variable order. | Step 1 prints the structure and asks for confirmation before plotting; the loader records struct expansion and type decoding in its notes, and refuses layouts it does not support. |
| F3.4 | Raster output or fonts too small at print size. | Vector output by default; smallest font measured and reported. |
| F3.5 | Colour palette not distinguishable in greyscale or by colour-blind readers. | Default palette is a published colour-blind-safe palette, and line styles or markers differ as well as colours. |
| F3.6 | Rounding that changes conclusions (for example two values that differ only after rounding). | Rounding rule stated per column and recorded in the audit log. Planned: the table check flags ties created by rounding (*not in the sample*). |

**Acceptance tests.** RF-01 to RF-09. Status in
[`acceptance-tests.md`](acceptance-tests.md), section 4.

### S4. Structured response to reviewers (`reviewer-response`)

**Status.** Tested sample at
[`skills/reviewer-response/`](../skills/reviewer-response/): `SKILL.md`,
`README.md`, scripts that split the reviews (`split_points.py`), build the
matrix, letter and consistency report (`build_response.py`) and check a
letter (`check_response.py`), all Python standard library; synthetic
reviews, original and revised manuscripts, their diff and a change log with
planted problems; the generated output; and 39 offline tests. In the
sample the matrix states are `made`, `partly made`, `declined`, `noted`,
and, for author input needed, `planned`, `not confirmed`, `not in diff`,
`no decision` or `incomplete`. A change is `made` only if the author's
change log marks it done and confirmed and, with a diff, the diff changes
its location.

**User.** An author who has received reviewer reports and is preparing a
revision and a response letter.

**Inputs.**
- The decision letter and reviewer reports. Required.
- The author's decisions and notes for each comment (what they changed, what
  they decline and why). Required, can be given incrementally.
- The revised manuscript or a `latexdiff`/diff against the original.
  Optional; enables location and claim checks.

**Outputs.**
- A response matrix: every reviewer comment split into atomic points,
  numbered `R<reviewer>.<point>`, each with status (`addressed`,
  `partially addressed`, `declined with reason`, `author input needed`),
  location of the change in the revised manuscript, and the author's reason.
- A response-letter draft in the conventional format (quote, response,
  location), built only from the author's decisions and the diff. Wherever
  the author has not supplied a decision, the letter contains the literal
  placeholder `[AUTHOR INPUT NEEDED: ...]`.
- A consistency check: points marked addressed but with no corresponding
  change in the diff; changes in the diff that no response mentions.

**Workflow.**
1. Split reviewer reports into atomic points; show the numbered list to the
   user and let them merge or split points.
2. Collect the author's decision for each point.
3. If a diff is supplied, locate each claimed change in it.
4. Draft the letter from the decisions, using neutral, courteous phrasing.
5. Run the consistency check and list open items.

**Failure modes and guards.**

| ID | Failure | Guard |
|---|---|---|
| F4.1 | A reviewer point is dropped or merged away. | Coverage check: every sentence of each report maps to at least one point. |
| F4.2 | The letter claims a change or an analysis that was not done. | Claims come only from author decisions; with a diff, each claimed change must be located or the claim is flagged. |
| F4.3 | The Skill writes new manuscript sections or new results "to address" a comment. | Out of scope; the Skill marks `author input needed` instead. |
| F4.4 | The Skill proposes citations to satisfy a reviewer. | Forbidden; if a reviewer asks for references, the point is marked `author input needed`. |
| F4.5 | Tone that is defensive or flattering. | Neutral phrasing; no praise of the reviewer beyond a single thank-you line. |
| F4.6 | "Polishing" the author's text changes what it claims. | Grammar edits only, on the author's request (D15): no added claim, number or citation and no change of meaning. The edited text goes back into the change log for the author to approve, and the letter checker is run again. |

**Acceptance tests.** RR-01 to RR-06. Status in
[`acceptance-tests.md`](acceptance-tests.md), section 4.

### S5. Literature authenticity and source verification (`source-verification`)

**User.** Any author, student or supervisor with a reference list, in
particular one drafted or cleaned up with AI help.

**Inputs.** A `.bib` file, or a reference list in any format that the agent
extracts into the JSON schema defined in the Skill. Required.

**Outputs.** A per-entry status (`VERIFIED`, `MATCHED`, `MISMATCH`,
`DOI_NOT_FOUND`, `NOT_FOUND`, `UNCHECKED`), retraction and correction flags,
the registry record next to the cited values, evidence URLs, a summary, and
the limits of the check. Markdown and JSON.

**Workflow.** As specified in
[`skills/source-verification/SKILL.md`](../skills/source-verification/SKILL.md):
extract, run `verify_refs.py` (or manual mode with the same rules),
classify, bounded follow-up, report.

**Failure modes and guards.**

| ID | Failure | Guard |
|---|---|---|
| F5.1 | The model "verifies" from memory. | Status may only come from a record retrieved in the session; without network every entry is UNCHECKED (tested). |
| F5.2 | A real DOI attached to the wrong paper passes because the DOI exists. | Title, first author and year are compared with the record, not just DOI existence (demo entry `hinton2015speech`). |
| F5.3 | NOT_FOUND presented as fabrication. | The report states that NOT_FOUND is not proof of fabrication. |
| F5.4 | Retracted work passes silently. | Crossref `updated-by` notices are reported as flags, independent of status (demo entry `wakefield1998`). |
| F5.5 | The model fills missing fields from memory during extraction. | Skill instructs to copy values exactly and leave gaps empty. |
| F5.6 | Verified is read as "supports the claim". | Every report says that verification covers metadata only. |
| F5.7 | Overly strict matching rejects correct citations (subtitles, accents, LaTeX). | Normalisation rules, subtitle tolerance and any-date year matching; covered by unit tests. |

**Acceptance tests.** SV-01 to SV-13. As of 2026-12-20, the automated tests
SV-01 to SV-08 and the live run SV-09 pass; the agent-level tests SV-10 to
SV-13 have not been run.

## 4. Release order

### 4.1 Decision

**All five Skills are free under MIT** (D16, Martin, 2026-12-22).

**S5 source verification was the first Skill built to a publishable
standard.** Chosen by Muse on 2026-12-20 (D1). It is built and tested at
[`skills/source-verification/`](../skills/source-verification/) (pull
request #1). S1 to S4 followed as tested samples (pull requests #2 and #4).

### 4.2 Criteria used to choose the first Skill (2026-12-20)

Scored 1 (weak) to 3 (strong). Kept as the record of the D1 decision.

| Criterion | S1 Review | S2 LaTeX | S3 Figures | S4 Response | S5 Sources |
|---|---|---|---|---|---|
| Size of audience (any field, any stage) | 3 | 2 | 2 | 2 | 3 |
| Result can be demonstrated with real, public inputs and outputs | 1 | 2 | 2 | 1 | 3 |
| Correctness can be tested automatically | 1 | 3 | 3 | 2 | 3 |
| Integrity risk if misused | 2 | 3 | 2 | 1 | 3 |
| Can be finished to a publishable standard by Day 2 | 1 | 2 | 1 | 1 | 3 |
| **Total** | 8 | 12 | 10 | 7 | **15** |

Reasons S5 came first:

- Fabricated and mis-attributed references are a problem in every field, so
  S5 reaches the widest audience.
- The demonstration is real: it queries the actual registries and the
  committed report is the actual output, reproducible offline from recorded
  responses.
- It is the Skill most clearly on the side of research integrity, which
  makes the boundaries of the whole pack credible.

Reasons S2 and S3 are the core of the pack:

- They are the most modelling-specific Skills and the most testable after
  S5 (scores 12 and 10).
- Their results come from scripts, not model estimates: every S2
  deterministic finding has a `file:line`, and every S3 table number is
  recomputed from the source data by independent code.

### 4.3 Tested samples and what has not been run (2026-12-21)

S2 and S3 samples and the MATLAB R2025a fixtures merged in pull request
#2. S1 and S4 samples and the S2 citation-key checks on branch
`claude/s1-s4`, merged in pull request #4 (merge commit `7ac7fa0`).

| Skill | Tested | NOT RUN |
|---|---|---|
| S1 | Synthetic manuscript with 8 planted flaws: the scanner reports the 4 deterministic ones at the answer-key locations and nothing else deterministic; it is silent on the clean control. The review checker rejects fabricated, misplaced or over-long quotes, outcomes and scores, new references, rewriting, dropped scanner findings and missing axis statuses. A sample review (written with the answer key known) passes the checker. 30 of 30 offline tests pass. | Agent sessions (PR-01, PR-04 to PR-07, I-01 to I-04, I-07, I-08); a public openly licensed paper; PDF or Markdown input; a new-user install test. |
| S2 | Planted-error project: all 8 planted deterministic errors found at the correct `file:line` with no other deterministic findings; 4 of 4 planted notation conflicts reported as `judgement` citing both locations. Citation project (two `.bib` files): all 7 planted citation errors found at the correct `file:line`; comment, verbatim, `@string`, `@comment` and e-mail traps not reported; BibTeX confirms the undefined keys, the key with spaces and the repeated entries. Clean controls: no findings, source files unchanged. Missing `\input`: no undefined-label or citation findings. `pdflatex` cross-check agrees on undefined and duplicate labels. 36 of 36 offline tests pass. | Real manuscripts (precision and recall unknown); Biber and `biblatex` projects; agent sessions (LC-04 as an agent test, I-01 to I-03, I-08); a new-user install test. |
| S3 | One figure and one booktabs table built by script from the same synthetic source data, read from `.csv`, `.npz`, Python-written `.mat` v7 and v7.3, and `.mat` v7 and v7.3 saved by MATLAB R2025a (all values bit-for-bit equal to the CSV). Every table number recomputed by independent code; hand-edited values fail the check. Measured width 88.9 mm, smallest text 7.0 pt, fonts embedded. Two diverged runs excluded under a stated user rule, logged and noted in the captions. 37 of 37 offline tests pass. | Real simulation output; MATLAB releases other than R2025a; agent sessions (RF-06, I-01 to I-05, I-08); a new-user install test; a specific journal's artwork requirements. |

| S4 | Synthetic reviews (11 points) and change log with 5 planted problems: all 11 points split and covered; only the 4 confirmed changes found in the diff (3 in full, 1 in part) are written as made; the planned, unconfirmed, undecided and not-in-diff points become `[AUTHOR INPUT NEEDED]`; the literature request gets no references; the unmentioned change in the diff is listed. The letter checker rejects invented changes, experiments, numbers and references, dropped or reworded points, and flattery. 39 of 39 offline tests pass. | Agent sessions (RR-01, RR-05, I-01 to I-04, I-06, I-08); a public open-peer-review record; the two-reader tone review (RR-06); a new-user install test. |

These results are on small fixtures written together with the checkers.
They do not measure accuracy on real manuscripts or real data.

## 5. Not built in the first release

These are excluded from the first release. Adding any of them needs
Martin's approval.

1. A marketplace, storefront or catalogue of third-party Skills.
2. User accounts, login, subscriptions, licence keys or usage metering.
3. A hosted web app, API or server that processes users' files.
4. Upload, storage or collection of manuscripts, data or reference lists.
5. Any feature that writes manuscript prose: paraphrasing, "humanising",
   expanding, translating or polishing paragraphs.
6. AI-text detection, detection scores, or anything that changes text to
   lower a detection score.
7. Reference suggestion or generation ("find citations for this claim").
8. Acceptance prediction, journal "fit" scores or any outcome promise.
9. Automatic editing of `.tex` or `.bib` files without an explicit request.
10. Integrations: Zotero, Overleaf, Word, reference-manager plugins, browser
    extensions.
11. Skills beyond the five listed (S1 to S5), including additional
    languages or variants of the five.
12. Analytics, tracking pixels or telemetry in the Skills.
13. Team or institutional plans, affiliate or referral programmes.
14. A claim-support checker that judges whether a cited source supports a
    sentence. It is the obvious next feature for S5 and is deliberately
    deferred: it requires reading full texts, which raises copyright and
    accuracy questions that the first release cannot answer.
15. Any price, payment, pre-order, paid tier or other monetisation (D16).

## 6. Decisions

Decisions recorded on 2026-12-20 from Muse's review of pull request #1,
including Martin's approvals relayed by Muse, on 2026-12-21 from Martin's
decisions on pull request #2, and on 2026-12-22 (D16).

D16 withdrew every decision about the cancelled paid pack (D3, D4, D4a, D5,
D8, D9, D11 and D13). Their wording is kept in the git history of this file (commit
`ff2fd6a` and earlier).

| # | Decision | Outcome | Who | Status |
|---|---|---|---|---|
| D1 | First Skill built to a publishable standard | S5 source verification | Muse | Decided |
| D2 | Licence for S5 | MIT ([`LICENSE`](../skills/source-verification/LICENSE)); extended to all five Skills by D16 | Martin | Approved |
| D6 | Location of the demo | Inside the Skill folder, so the installed folder is self-contained | Muse | Decided |
| D7 | Whether Codex wires the Skills' tests (`skills/*/tests`) into `tests/` and CI | Yes: `.github/workflows/offline-skills.yml` runs all five suites on every push and pull request | Codex | Done (pull request #6) |
| D10 | MATLAB-saved `.mat` fixtures for S3 | R2025a v7 and v7.3 files supplied by Martin, added with tests (pull request #2) | Martin | Done 2026-12-21 |
| D12 | MATLAB plotting templates and MATLAB script generation in S3 | Both dropped: S3 is a Python audit pipeline only, stated plainly in the S3 `README.md` and in [`free-pack.md`](free-pack.md) | Martin | Decided 2026-12-21; script generation confirmed after pull request #4 |
| D14 | Citation-key checks in S2 | Implement and keep them in LC-01. Implemented in the sample; LC-01 passes | Martin | Decided 2026-12-21 |
| D15 | Grammar edits in S4 | Allowed on the author's request: grammar only, no added claims, numbers or citations, meaning unchanged (F4.6) | Martin | Decided 2026-12-21 |
| D16 | Pricing and licence of the pack | No pricing. All five Skills are free and open source under MIT (copyright (c) 2026 Martin; `LICENSE` in every Skill folder, `license: MIT` in every `SKILL.md`). The paid pack, the pre-sale, all price points and the 20-contacts / 5-payments validation test are cancelled. Distribution and real user feedback come first; monetisation is off the table until people actually use the Skills. New success measures in section 7 | Martin | Decided 2026-12-22 |

## 7. Success measures (from 2026-12-22)

Decided by Martin with D16. They replace the cancelled 20-contacts /
5-payments threshold. They are recorded, not pass/fail: there is no
threshold and no stop rule attached to them yet. Muse records them in the
validation ledger with the date and the source of each number.

| Measure | What counts | Source |
|---|---|---|
| GitHub stars | Stargazers of this repository. | The repository page or `GET /repos/liuyw0618/skill-test` (`stargazers_count`). |
| Saves | Saves or bookmarks of a post about the Skills, on a platform that shows that number to the poster. | The platform's own counter, per post, with a link to the post. |
| Real installs | A person reports, in an issue, discussion or direct message, that they installed one of the Skills in their own agent, naming the Skill and the agent. | The report itself, linked or quoted. GitHub clone and download counts are recorded separately and are not called installs. |
| Issues | Issues opened in this repository by people outside the project. | The issue list, excluding issues opened by Martin or the AI collaborators. |
| Feedback | Any written comment from a user about using a Skill (issue, discussion, reply, message), whether positive or negative. | Linked or quoted, with the date. |

Rules:

1. The Skills contain no analytics, tracking or telemetry (section 5,
   item 12). Installs are never counted from inside a Skill.
2. A number without a source is not recorded (see
   [`academic-integrity.md`](academic-integrity.md) section 5, rule 3).
3. No fake engagement: no buying or trading stars, no asking collaborators
   to star or save, no automated messages.
4. Feedback that reports a wrong finding or an integrity problem is handled
   as a bug (an issue, and for integrity the `integrity` label), not only
   counted.
