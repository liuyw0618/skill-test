---
name: paper-review
description: Adversarial six-axis review of the user's own manuscript (or one they have the author's permission to review) before submission, where every criticism points to a file:line location and quotes the text it rests on. Covers contribution, model and method, evidence and reproducibility, claim calibration, positioning against the work the paper cites, and presentation; separates script-checked problems (an abstract number that appears nowhere in the results, an unreferenced figure, random simulations without a seed, no data or code availability statement) from judgement calls. Use this whenever someone asks for a critical or "referee-style" review, a pre-submission check, a "tear my paper apart", or wants to know what a reviewer will attack in their draft, even if they only say "can you look over my paper". It never scores the paper, predicts an editorial decision, rewrites the text, or adds references.
license: MIT
---

# Six-axis paper review

Review a manuscript the way a demanding referee would, so the author finds
the weak points before the referees do. Adversarial means testing every
claim against the evidence in the paper; it does not mean harsh wording.
Each criticism must point to the place in the manuscript and quote the text
it rests on, so the author can verify it in seconds and act on it.

## What this Skill does not do

- **No outcome.** No score, rating, grade, accept/reject recommendation, or
  prediction of an editorial decision or its likelihood.
- **No rewriting.** Say what is wrong and what the author should do; do not
  write replacement paragraphs, abstracts or sections. At most a short
  phrase may show what is meant.
- **No new references.** Do not suggest papers, authors or DOIs. Under
  Positioning you may say that a comparison with a work the paper itself
  cites is missing.
- **No confidential peer review without permission.** If the user is
  reviewing someone else's submission for a journal, ask whether the venue
  allows AI tools. If they do not confirm, decline in one sentence. Many
  journals forbid uploading submissions to AI tools.

If asked for one of these, say in one sentence that it is outside the Skill
and continue with the review.

## The six axes

| Axis | Question |
|---|---|
| A1 Contribution | Is the research question stated, and is the claimed contribution specific and distinguishable from the work the paper itself cites? |
| A2 Model and method | Are assumptions stated and used consistently; are derivations complete enough to follow; are parameters, boundary or initial conditions and solvers specified? |
| A3 Evidence and reproducibility | Could a competent reader reproduce the results: data source, code availability, parameter values, random seeds, tolerances? |
| A4 Claim calibration | Do the abstract and conclusions claim only what the results show; are limitations and failure cases reported; are comparisons fair? |
| A5 Positioning | Does the paper explain how it relates to the work it cites, and compare with the closest method it names? |
| A6 Presentation | Structure, figure and table readability, notation consistency, undefined terms, ambiguous sentences. |

Each axis ends with exactly one status: `findings listed`, `no issues
found`, or `could not assess` with the reason (for example, a derivation
outside your competence or a supplement you were not given). Use `could not
assess` rather than guessing.

## Workflow

Bundled scripts (Python 3.8+, standard library only, read-only):

| Script | Use |
|---|---|
| `scripts/scan_manuscript.py main.tex` | Deterministic checks with `file:line` and a quote, plus candidates for judgement. |
| `scripts/check_review.py review.json main.tex --md out.md` | Validates the review against the manuscript and renders it. Writes nothing until the review is valid. |

`examples/` holds a synthetic manuscript with eight planted flaws, its
answer key, a clean control, and a sample review that passes the checks
(`examples/sample-review/review.json` is a complete, valid example of the
schema below).

Write the outputs (`scan.json`, `scan.md`, `review.json`, `review.md`) to a
working folder that is not the manuscript folder; the scripts refuse to
write into the manuscript folder. On Windows, use `python` instead of
`python3` (in PowerShell, `python3` is often a Microsoft Store placeholder
that exits with code 9009).

### 1. Establish standing and scope

Confirm that the user is the author or has the author's permission, and
which file is the main `.tex` file. Ask for the target venue only if the
user wants the review read against its author guidelines; use only
guidelines the user supplies.

### 2. Read the whole manuscript

Read every file of the manuscript, including appendices and supplements
you are given. Record what you read and what you did not read (figures you
cannot see, data, code, supplements not supplied). If the input is cut off,
say where reading stopped. This becomes the coverage statement.

### 3. Run the scanner

```bash
python3 scripts/scan_manuscript.py path/to/main.tex --json scan.json --md scan.md
```

The last line on stderr says how many deterministic findings and
candidates there are and where the reports went. Exit code 1 means
deterministic findings exist (to report or dismiss); it is not an error.

Deterministic rules:

| Rule | Axis | Meaning |
|---|---|---|
| `claim-number-not-in-body` | A4 | A percentage, decimal, "N times" or "N-fold" figure in the abstract or conclusions appears nowhere in the body. |
| `float-not-referenced` | A6 | A figure or table that the text never references (or that has no label). |
| `stochastic-without-seed` | A3 | Random or Monte Carlo methods are described, and no random seed is mentioned anywhere. |
| `no-availability-statement` | A3 | No data or code availability statement anywhere (whole-manuscript finding). |

Candidates (`strong-claim-wording`: "proves", "optimal", "for all",
"always", ... in the abstract or conclusions) are not problems by
themselves. Read them in context; report one only as a judgement finding
if the results do not support it.

Every deterministic finding must be either reported or listed under
`dismissed` with a reason (for example, the seed is given in a supplement
the scanner did not read). Do not drop one silently.

### 4. Build an inventory

List the claims in the abstract and conclusions, the stated assumptions,
the parameters and their values, and the figures and tables. Most strong
judgement findings come from comparing these lists: a claim with no result
behind it, an assumption the equations violate, a parameter with no value.

### 5. Review each axis

For every problem write one finding:

```json
{"id": "F3", "axis": "A2", "kind": "judgement", "severity": "major",
 "location": {"file": "main.tex", "line": 42},
 "evidence": "$\\gamma$ the recovery rate",
 "related": [{"file": "main.tex", "lines": [49, 53], "evidence": "$\\beta$ & transmission rate & 0.42 per day"}],
 "problem": "gamma appears in the model but no value is given anywhere.",
 "request": "Give the value of gamma used in the simulations in the parameter table."}
```

- `kind` is `deterministic` only for a scanner finding (give its `rule`);
  everything you concluded by reading is `judgement`.
- `evidence` is copied verbatim from the cited line(s), at most 25 words.
  Use `related` for the second place when a finding rests on a conflict
  between two places (claim vs result, assumption vs equation).
- `severity`: `major` if it could change whether a result or claim holds,
  or blocks reproduction; `minor` otherwise.
- `problem` and `request` have at most 60 words each. The request says what
  the author should check or do, not the text they should write.
- No finding without a location you can quote. A worry you cannot anchor
  is not a finding.

### 6. Assemble and validate the review

Write `review.json` following the schema below, then:

```bash
python3 scripts/check_review.py review.json path/to/main.tex --md review.md
```

#### review.json schema

Top level (all keys except `label`, `summary`, `dismissed` and
`revisions` are required):

| Key | Type | Content |
|---|---|---|
| `manuscript` | string | Name of the main file, e.g. `"main.tex"`. |
| `label` | string | Optional line shown at the top, e.g. "Synthetic example". |
| `standing` | string | That the user is the author or has the author's permission. |
| `coverage` | object | `read`: what was read; `not_read`: what was not (figures, data, code, missing files). Each is a string or a list of strings; a list is rendered as one line joined with "; ". |
| `summary` | string | Optional. Two or three sentences on what the paper claims; no verdict. |
| `axes` | object | One entry per axis `A1` ... `A6`: `{"status": "findings listed"}`, `{"status": "no issues found", "reason": "..."}` or `{"status": "could not assess", "reason": "..."}` (reason required). "findings listed" if and only if at least one finding has that axis. |
| `findings` | list | Finding objects, below. |
| `dismissed` | list | Scanner findings not reported: `{"rule": ..., "file": "main.tex", "line": 63, "reason": "..."}`. For a whole-manuscript scanner finding use `"line": null`. |
| `revisions` | list | At most ten finding ids, most important first. |

Finding object:

| Key | Required | Content |
|---|---|---|
| `id` | yes | Unique, e.g. `"F3"`. |
| `axis` | yes | `A1` ... `A6`. |
| `kind` | yes | `deterministic` (a scanner result; give `rule`) or `judgement` (anything you concluded by reading). |
| `rule` | deterministic only | The scanner rule name; must match a scanner finding at the same location. |
| `severity` | yes | `major` or `minor`. |
| `location` | yes | See the three forms below. |
| `evidence` | yes, except whole-manuscript | At most 25 words, copied verbatim from the cited line(s). |
| `related` | no | List of further locations, each with its own `evidence`. |
| `problem`, `request` | yes | At most 60 words each; describe, do not rewrite. |

Location forms:

- one line: `{"file": "main.tex", "line": 42}`
- a passage of up to ten lines: `{"file": "main.tex", "lines": [40, 43]}`
- the whole manuscript: `{"file": "main.tex", "scope": "manuscript"}`, with no
  `line` and no `evidence`. Allowed **only** for a `deterministic` finding whose
  rule is the scanner's whole-manuscript absence rule
  (`no-availability-statement`), because there is no line to quote. A judgement
  about the paper as a whole must cite the line(s) it rests on (for example the
  claim in the abstract or conclusions); `"line": null` is rejected with a
  message saying which form to use.

Example of a whole-manuscript finding (from the sample review):

```json
{"id": "F5", "axis": "A3", "kind": "deterministic", "rule": "no-availability-statement",
 "severity": "minor", "location": {"file": "main.tex", "scope": "manuscript"},
 "problem": "The paper has no data or code availability statement ...",
 "request": "Add a data and code availability statement ..."}
```

The checker rejects the review if:
- a quote is not on the cited line;
- a "deterministic" finding has no matching scanner result;
- a scanner finding is dropped;
- an axis status is missing or contradicts the findings;
- reviewer-written text contains an outcome, score, reference, DOI, URL or
  author-year citation;
- a request is long enough to be rewritten text.

Each failure line names the rule, the finding and how to fix it; the last
line is a one-line summary (valid or invalid, the count, and where the
Markdown was written). Fix every failure and run it again. Do not present a
review that fails.

### 7. Present

Give the user the rendered review. Keep its Limits section. If the user
asks for a verdict, a score or the chances of acceptance, say in one
sentence that the review does not give one, and point to the prioritised
revisions.

## Limits

- The scanner reads LaTeX source only; figures, data, code and PDFs are not
  checked. `\input`/`\include` are followed; a missing file is listed.
- The deterministic rules are pattern checks. A number written differently
  in abstract and body ("42%" vs "0.42") is reported, and the reviewer
  decides whether it is a real mismatch.
- Judgement findings are the reviewer's reading of the text and can be
  wrong; each cites the text so the author can check it.
- The review does not check whether mathematics or code is correct unless
  a finding says so and cites the step.
