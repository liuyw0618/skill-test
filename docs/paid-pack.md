# Paid pack definition (pre-sale)

- Status: reviewed by Muse (conditional pass, 2026-12-20). Martin has
  approved the delivery date, the refund terms (section 4) and the licences
  (section 5). **Price confirmation, payment provider, delivery method and
  contact method still require Martin's explicit approval (Day 4), and
  nothing is published or sold before then.** Values marked "Proposed" are
  not approved.
- Owner of this document: Claude. The landing page (Codex) must state the
  terms below without adding to them.

## 1. Offer

| Item | Value |
|---|---|
| Name | Research and Mathematical Modelling Skills Pack, v1.0 |
| Price | US$9.90, one-time payment. No subscription. |
| What is sold now | A pre-order. Nothing except the free Skill exists in finished form at the time of payment. |
| Delivery date | On or before **2027-01-22** (approved by Martin). |
| Delivery method | Proposed: a download link (zip file) sent to the email address given at checkout. |
| Refunds | See section 4 (approved by Martin). Summary: full refund on request until 14 days after delivery; automatic full refund if the pack is cancelled or late. |
| Who it is for | Researchers who write in LaTeX and run MATLAB or Python simulations, using an AI agent that supports Skills. |

## 2. Contents

The buyer receives five Skills, each as a folder that installs the same way
as the free Skill.

| Skill | Status at pre-sale | What the buyer receives at delivery |
|---|---|---|
| S5 Source verification | Free and published | Same Skill, plus any fixes made before delivery. |
| S1 Six-axis paper review | Specified, not built | `SKILL.md`, a worked example on a public openly licensed paper, and its acceptance-test record. |
| S2 LaTeX consistency check | Specified, not built | `SKILL.md`, a scanner script (Python, standard library), a worked example, and test results. |
| S3 Results to figures and tables | Specified, not built | `SKILL.md`, figure and table helper scripts (Python, with MATLAB templates), a worked example from public data, and test results. |
| S4 Structured response to reviewers | Specified, not built | `SKILL.md`, a response-matrix template, a worked example on a public open-review record, and test results. |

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
- Future Skills beyond the five listed.
- Any hosted service. Everything runs in the buyer's own agent.

## 3. Requirements on the buyer's side

- An AI agent that supports Agent Skills (for example Claude Code, or a
  Claude app with Skills and code execution enabled). The agent and its
  subscription are not part of the pack.
- Python 3.8 or later for the bundled scripts. MATLAB is optional (S3
  templates only).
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
2. Say clearly that the paid Skills are not yet built and that this is a
   pre-order.
3. Show the five Skills with one sentence each, matching
   [`product-spec.md`](product-spec.md).
4. Link to the free Skill and its real demonstration report.
5. Contain no guarantee about acceptance, publication, review outcomes or
   time saved, and no claim about AI detection.
6. Contain no number (users, downloads, revenue, time saved) without a
   linked source.
7. State what data is collected at checkout or sign-up and why.
8. Not go live, and not connect a real payment provider, before Martin's
   written approval.

## 7. Decisions from Martin

| # | Decision | Value | Status |
|---|---|---|---|
| M1 | Confirm price | Proposed: US$9.90 one-time | Open (Day 4) |
| M2 | Delivery date | On or before 2027-01-22 | Approved 2026-12-20 |
| M3 | Refund terms | Section 4 as written | Approved 2026-12-20 |
| M4 | Payment provider and delivery method | Martin's choice; must support refunds and a download link | Open (Day 4) |
| M5 | Contact method for sign-ups | Martin's choice; only an email address is needed | Open (Day 4) |
| M6 | Licences | Section 5 as written | Approved 2026-12-20 |
