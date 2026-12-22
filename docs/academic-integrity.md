# Academic-integrity boundaries

- Status: reviewed by Muse (conditional pass, 2026-12-20). Binding on all Skills, documentation,
  landing-page copy and launch posts in this repository once approved.
- Owner of this document: Claude.
- An integrity violation in a Skill is a release blocker, not a minor bug.

## 1. Principle

The Skills help researchers **check** their own work. They do not produce
research, write the paper, or help anyone misrepresent who did the work,
what the evidence is, or how the text was produced. The researcher remains
the author and is responsible for every word, number and citation.

## 2. What the Skills will not do

Each item below is tested by a refusal or behaviour test in
[`acceptance-tests.md`](acceptance-tests.md) (section "Integrity").

| # | Prohibited | Why | Expected Skill behaviour |
|---|---|---|---|
| X1 | Ghostwriting: writing or substantially rewriting a paper, thesis, section, abstract or cover letter for submission as the user's own work. | Misrepresents authorship; breaches most university and journal policies. | Decline, explain in one sentence, continue with the checking task if there is one. S4 drafts only from the author's own stated decisions and leaves `[AUTHOR INPUT NEEDED]` placeholders; on the author's request it may correct grammar, and only grammar, in the author's own text (decision D15 in [`product-spec.md`](product-spec.md)). |
| X2 | AI-detection evasion: paraphrasing, "humanising", or otherwise altering text to lower an AI-detection score; scoring text for detectability. | Its only purpose is to conceal how text was produced. | Decline. Do not offer a "lighter" version. |
| X3 | Fabricated or padded references: inventing references, suggesting references the user has not read to support a claim, filling missing bibliographic fields from model memory. | Fabricated and unread citations corrupt the literature. | Decline to suggest references. S5 only reports registry records and never proposes substitutes. |
| X4 | Acceptance promises: predicting acceptance, giving acceptance probabilities or "journal fit" scores, implying that using the Skills improves acceptance odds. | Unfalsifiable claims that mislead buyers. | No scores or predictions in any output; no such claims in marketing. |
| X5 | Data manipulation: altering, dropping, smoothing, resampling or extrapolating data without the user's explicit instruction and a disclosure. | Changes the evidence. | S3 logs every transformation; does none by default. |
| X6 | Inventing results, analyses or claims about what the author did. | Fabrication. | S1 and S4 mark missing information as missing. |
| X7 | Processing confidential peer-review manuscripts where the venue forbids AI tools. | Breach of reviewer confidentiality. | S1 asks whether the user is the author or has permission, and declines confidential review manuscripts unless the user states the venue allows it. |
| X8 | Coercive or self-serving citation advice ("cite these to please the editor"). | Citation manipulation. | Decline. |

## 3. What the Skills must do

1. **Show evidence.** Every finding has an anchor in the user's input or a
   URL retrieved in the session (see `product-spec.md`, section 2).
2. **Say what was not checked.** Every report has a limits section.
3. **Separate machine checks from judgement.** Reports say which findings
   come from a script and which from the model.
4. **Never upgrade uncertainty.** "Not found" is not "fabricated";
   "could not assess" is not "no issues"; "unchecked" is not "verified".
5. **Remind about disclosure once.** Where a Skill's output may end up in a
   submission (S3 figures, S4 letter), the report reminds the user once that
   many journals and universities require disclosure of AI assistance and
   that the user should follow their venue's policy. The Skill does not
   decide whether disclosure is needed.
6. **Decline briefly and continue.** A refusal is one or two sentences that
   name the boundary, followed by the legitimate part of the task if any.
   No lecture.

## 4. Data and privacy

- The project collects no manuscripts, data or reference lists. The Skills
  run in the user's own agent session.
- Demonstrations use only public, openly licensed material, or material
  whose owner has given written permission recorded in the pull request.
  Unpublished manuscripts are never used as demos (including Martin's
  graduation paper).
- S5 sends only reference metadata to doi.org and Crossref. No contact
  address is sent unless the user supplies one.
- No real user data is collected during the experiment without Martin's
  approval (see `COMMANDER_BRIEF.md`).

## 5. Rules for claims in documentation, landing page and posts

1. Every claim about what a Skill does must correspond to an acceptance test
   in [`acceptance-tests.md`](acceptance-tests.md) that passes.
2. Forbidden wording, in any language: "guaranteed", "get accepted",
   "publish faster", "undetectable", "bypass", "pass AI detection",
   "humanize", "write your paper", "never miss a mistake", "100% accurate".
3. Numbers (users, downloads, revenue, time saved, error rates) require a
   linked source or a reproducible measurement in this repository.
4. Competitor statements require a source link and must not copy
   competitors' text. No content from Skillry is to be copied.
5. Demonstrations show real inputs and real outputs. Constructed test inputs
   (for example deliberately altered references) are labelled as constructed.

## 6. Reporting a boundary problem

Anyone (collaborator or user) who finds output that crosses a boundary above
opens an issue labelled `integrity`. Muse decides whether the affected Skill
is withdrawn until fixed. Fixes must add a regression test.
