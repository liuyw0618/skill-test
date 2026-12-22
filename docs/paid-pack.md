# Paid pack definition (pre-sale)

- Status: reviewed by Muse (conditional pass, 2026-12-20); updated
  2026-12-21 to the final pack decided by Martin (S5 free; S1, S2, S3, S4
  paid; S2 + S3 as the anchor) and to the S2 and S3 samples merged in pull
  request #2; updated again 2026-12-21 with Martin's decisions M9 and M10
  and with the S1 and S4 samples and S2 citation-key checks on branch
  `claude/s1-s4` (merged in pull request #4, merge commit `7ac7fa0`);
  updated again 2026-12-21 with decisions M9 (extended) and M12, and the
  agent-session and install test plan ([`agent-tests.md`](agent-tests.md)).
  Martin has approved the delivery date, the refund terms (section 4) and
  the licences (section 5). **Price confirmation, payment
  provider, delivery method and contact method still require Martin's
  explicit approval (Day 4), and
  nothing is published or sold before then.** Values marked "Proposed" are
  not approved.
- Owner of this document: Claude. The landing page (Codex) must state the
  terms below without adding to them.

## 1. Offer

| Item | Value |
|---|---|
| Name | Research and Mathematical Modelling Skills Pack, v1.0 |
| Price | US$9.90, one-time payment. No subscription. |
| What is sold now | A pre-order. On 2026-12-21 the free Skill (S5) is finished; the four paid Skills (S1 to S4) exist as tested samples, none of them finished. |
| Delivery date | On or before **2027-01-22** (approved by Martin). |
| Delivery method | Proposed: a download link (zip file) sent to the email address given at checkout. |
| Refunds | See section 4 (approved by Martin). Summary: full refund on request until 14 days after delivery; automatic full refund if the pack is cancelled or late. |
| Who it is for | Researchers who write in LaTeX and run MATLAB or Python simulations, using an AI agent that supports Skills. |

## 2. Contents

The buyer receives the four paid Skills, plus the free Skill, each as a
folder that installs the same way as the free Skill. S2 and S3 are the
anchor of the pack: the Skills whose results are computed and checked by
bundled scripts on the buyer's own LaTeX source and simulation data.

| Skill | Offer | Status on 2026-12-21 | What the buyer receives at delivery |
|---|---|---|---|
| S2 LaTeX consistency check (`latex-consistency`) | Paid, anchor | Tested sample: 36 offline tests pass on two synthetic planted-error projects (labels and references; citation keys), their clean controls and a missing-input project. Citation-key checks are implemented: undefined keys, duplicate and unused bibliography entries, keys with spaces or differing only in case, each with `file:line`, cross-checked against BibTeX. Not yet run on real manuscripts or in agent sessions. Patch generation is not implemented. | `SKILL.md`, a read-only checker script (Python, standard library), worked examples with an answer key, and test results. |
| S3 Simulation figures and tables (`simulation-figures`) | Paid, anchor | Tested sample: 37 offline tests pass on synthetic convergence data read from `.csv`, `.npz` and `.mat` v7 and v7.3, including files saved by MATLAB R2025a. Not yet run on real simulation output or in agent sessions. | `SKILL.md`, Python scripts (data loading, booktabs table writer and checker, exclusion log, PDF measurement), a before/after worked example on clearly labelled synthetic data, and test results. **S3 is a Python audit pipeline only** (decision M9): it reads MATLAB `.mat` files without MATLAB, and includes no MATLAB plotting templates and no MATLAB script generation. |
| S1 Six-axis paper review (`paper-review`) | Paid | Tested sample: 30 offline tests pass on a synthetic manuscript with 8 planted flaws (4 script-checked, 4 judgement) and a clean control; the scanner finds the 4 script-checked flaws and is silent on the control, and the review checker rejects unanchored quotes, outcomes, scores and new references. Not yet run in agent sessions or on a real paper. | `SKILL.md`, a manuscript scanner and a review checker (Python, standard library), the synthetic worked example, a worked example on a public openly licensed paper, and its acceptance-test record. |
| S4 Structured response to reviewers (`reviewer-response`) | Paid | Tested sample: 39 offline tests pass on synthetic reviews (11 points), a synthetic revision and its diff, and a change log with 5 planted problems; only confirmed changes found in the diff are written as made, the rest are marked `[AUTHOR INPUT NEEDED]`, and the letter checker rejects invented changes, numbers and references. Not yet run in agent sessions or on a public open-review record. | `SKILL.md`, scripts that split the reviews, build the response matrix and letter draft, and check the letter (Python, standard library), the synthetic worked example, a worked example on a public open-review record, and test results. |
| S5 Source verification | Free (MIT) | Finished and tested in this repository; not yet published | Same Skill, plus any fixes made before delivery. |

Each Skill is specified in [`product-spec.md`](product-spec.md). A Skill is
included in the delivered pack only if it passes its acceptance tests in
[`acceptance-tests.md`](acceptance-tests.md). If a Skill cannot pass by the
delivery date, buyers are told which one before the date and may choose a
full refund (section 4).

Also included:

- Installation instructions for Claude Code and the Claude apps.
- Fixes for installation and documentation problems reported within 30 days
  of delivery.

Not included:

- Any human service: no manuscript review, editing, consulting or support
  calls.
- Any guarantee about review outcomes, acceptance or publication.
- Future Skills beyond the five listed (S1 to S4 paid, S5 free).
- Any hosted service. Everything runs in the buyer's own agent.

## 3. Requirements on the buyer's side

- An AI agent that supports Agent Skills (for example Claude Code, or a
  Claude app with Skills and code execution enabled). The agent and its
  subscription are not part of the pack.
- Python 3.8 or later for the bundled scripts. S3 also needs NumPy,
  Matplotlib, SciPy (`.mat` v7), h5py (`.mat` v7.3) and pypdf. MATLAB is not
  required: S3 reads `.mat` files without it.
- Internet access to `doi.org` and `api.crossref.org` for S5.

## 4. Refund terms (approved by Martin, 2026-12-20)

1. **Before delivery:** full refund on request, for any reason.
2. **After delivery:** full refund on request within 14 days of the delivery
   email, for any reason. No need to delete or return files, but the licence
   ends.
3. **If the project stops:** if the validation threshold (20 contacts or 5
   payments) is not met on Day 7, the pre-sale is cancelled and every payment
   is refunded in full within 7 days, without a request.
4. **If delivery is late:** if the pack is not delivered by the delivery date,
   every buyer receives a full refund within 7 days unless they reply asking
   to keep the order.
5. **If a Skill is dropped:** a buyer may take a full refund under rule 2
   even after 14 days if any Skill listed in section 2 is missing from the
   delivered pack.
6. Refunds go to the original payment method. The seller bears payment
   processing fees. (Martin to confirm whether the chosen processor returns
   fees.)

## 5. Licence (approved by Martin, 2026-12-20)

- Free Skill: MIT licence ([`LICENSE`](../skills/source-verification/LICENSE)).
- Paid pack: use in your own research, teaching and study, on any number of
  your own devices. No redistribution or resale of the pack files.

## 6. Rules for the pre-sale page

These are acceptance criteria for the landing page (tests P-01 to P-08 in
[`acceptance-tests.md`](acceptance-tests.md)). The page must:

1. State the price, the delivery date, the delivery method and all refund
   rules from section 4 above the payment button.
2. Say clearly that this is a pre-order, that the paid Skills (S1 to S4)
   exist as tested samples and none is finished, as in section 2.
3. Show the four paid Skills and the free Skill with one sentence each,
   matching [`product-spec.md`](product-spec.md), with S2 + S3 presented as
   the anchor of the pack.
4. Link to the free Skill and its real demonstration report.
5. Contain no guarantee about acceptance, publication, review outcomes or
   time saved, and no claim about AI detection.
6. Contain no number (users, downloads, revenue, time saved) without a
   linked source.
7. State what data is collected at checkout or sign-up and why.
8. Not go live, and not connect a real payment provider, before Martin's
   written approval.
9. State plainly that S3 is a Python audit pipeline only: it reads MATLAB
   `.mat` files, but includes no MATLAB plotting templates and no MATLAB
   script generation (decision M9).

## 7. Decisions from Martin

| # | Decision | Value | Status |
|---|---|---|---|
| M1 | Confirm price | Proposed: US$9.90 one-time | Open (Day 4) |
| M2 | Delivery date | On or before 2027-01-22 | Approved 2026-12-20 |
| M3 | Refund terms | Section 4 as written | Approved 2026-12-20 |
| M4 | Payment provider and delivery method | Martin's choice; must support refunds and a download link | Open (Day 4) |
| M5 | Contact method for sign-ups | Martin's choice; only an email address is needed | Open (Day 4) |
| M6 | Licences | Section 5 as written | Approved 2026-12-20 |
| M7 | Pack contents | S5 free; S1, S2, S3, S4 paid; S2 + S3 as the anchor | Decided 2026-12-21 |
| M8 | One-line `license` field in the paid `SKILL.md` files ("Research Skills Pack licence - personal and research use; no redistribution") | Unchanged until Martin confirms it or supplies a full licence text | Open |
| M9 | Whether S3 at delivery includes MATLAB plotting templates or MATLAB script generation (templates were promised in the 2026-12-20 version of this page) | Both dropped: S3 is a Python audit pipeline only, stated plainly before sale (section 2; section 6, rule 9). It reads MATLAB data files and produces figures with Python | Decided 2026-12-21 (script generation confirmed after pull request #4) |
| M10 | Refund rule 3 cancels the pre-sale if the Day 7 validation threshold is not met, while Martin has decided to build the final version whatever that result | Keep rule 3 as written | Decided 2026-12-21 |
| M11 | S2 citation-key checks (promised in LC-01) | Implement before delivery; keep them in LC-01 | Decided 2026-12-21; implemented in the sample (LC-01 PASS) |
| M12 | Grammar edits in S4 response letters | Allowed on the author's request: grammar only, no added claims, numbers or citations, meaning unchanged | Decided 2026-12-21 |
