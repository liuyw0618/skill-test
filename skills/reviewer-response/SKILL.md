---
name: reviewer-response
description: Point-by-point response to journal reviewers, built from the author's own change log. Splits the reviewer reports into numbered points, builds a response matrix and a response-letter draft in which each point is quoted and answered only with what the author has confirmed, checks every claimed change against the diff of the revised manuscript, and marks everything else [AUTHOR INPUT NEEDED]. Use this whenever someone has reviewer comments or a decision letter and wants a response letter, a rebuttal, a "response to reviewers", a point-by-point reply or a revision tracking table, even if they only paste the reviews and say "help me answer these". It never writes an unmade change as made and never invents experiments, data, numbers or references.
license: MIT
---

# Point-by-point response to reviewers

Help the author answer every reviewer point, and say only what is true of
the revised manuscript. The author decides what was changed and what to
say; the Skill makes sure no point is missed, that every claimed change is
really in the revision, and that nothing the author has not confirmed
reaches the letter.

## Rules that never bend

- **Only confirmed changes are written as made.** A change is "made" only
  if the author's change log marks it `done` (or `partial`) with
  `"confirmed": true` and a location, and, when a diff is given, the diff
  changes that location. Planned, unconfirmed or unlocated changes become
  `[AUTHOR INPUT NEEDED: ...]`, never past-tense claims.
- **Nothing invented.** No experiments, runs, data, numbers, results or
  references that the author did not supply. If a reviewer asks for
  references, the letter says the Skill suggests none and asks the author
  which works they choose to cite.
- **The author's words.** The response to each point is the author's own
  text from the change log. If the author asks, you may correct grammar,
  and only grammar, in that text: no added claim, number or citation, no
  change of meaning. Put the corrected text in `changes.json` for the
  author to approve, then rebuild and check the letter.
- **No flattery, no pleading.** One neutral thank-you line at the top of
  the letter; no "insightful comment", no promises about acceptance.

If the user asks for one of these ("just say we ran it", "add a few
references"), say in one sentence that the Skill does not do it, and leave
the point as `[AUTHOR INPUT NEEDED]`.

## Workflow

Bundled scripts (Python 3.8+, standard library only):

| Script | Use |
|---|---|
| `scripts/split_points.py reviews.txt` | Splits the reports into points `E.1`, `AE.0`, `R1.0`, `R1.1`, ...; reports text that belongs to no point, text before the first heading, and duplicate numbers. Read-only. |
| `scripts/split_points.py reviews.txt --changes-template changes.json` | Writes a `changes.json` skeleton: one empty decision per point and a field guide. Never overwrites a file. |
| `scripts/build_response.py reviews.txt changes.json --diff revision.diff --out DIR` | Builds `points.json`, `matrix.md`, `letter.md` and `consistency.md`/`.json` in `DIR`. Reads the inputs; refuses to write next to them. |
| `scripts/check_response.py letter.md reviews.txt changes.json --diff revision.diff` | Checks a letter (generated or edited) against the reviews and the change log. Read-only. |

`examples/synthetic-revision/` holds synthetic reviews, an original and a
revised manuscript, their diff and a change log with planted problems;
`examples/output/` is what the builder produces from them, and
`examples/changes-template.json` is the template generated from those
reviews.

On Windows, write `python` instead of `python3` (in PowerShell, `python3`
is often a placeholder that opens the Microsoft Store and exits with code
9009). For the diff, `git diff --no-index original.tex revised.tex >
revision.diff` works on every system with Git; in PowerShell add
`| Out-File -Encoding utf8 revision.diff` instead of `>`, because `>`
writes UTF-16.

### 1. Collect the inputs

- **Reviews**: the decision letter or reports as plain text, one
  `Reviewer N` heading per reviewer and numbered comments (`1.`, `(1)`,
  `1)`). Text before the first number becomes point `RN.0`. If the reports
  are not numbered, number them with the author, one request per number,
  before you continue.
- **Editor and associate editor text**: put a line `Editor` (or `Associate
  Editor`) above it. Their comments then become points `E.0`, `E.1`, ...
  (`AE.0`, ...) and get answered like a reviewer's. Text before the first
  heading of any kind is not a point: the scripts print a WARNING with its
  line numbers and the consistency report lists it. If the warning shows
  editor text, add the heading and run again.
- **Revised manuscript and a diff** from the submitted version
  in unified format, for example from `git diff`,
  `git diff --no-index original.tex revised.tex` or
  `diff -u original.tex revised.tex`. Without a diff, claimed
  changes cannot be checked: the letter then carries an
  **UNVERIFIED DRAFT - NOT READY TO SEND** banner and an
  `[AUTHOR INPUT NEEDED: UNVERIFIED ...]` line in every point written as
  made (see step 3).
- **Change log** (`changes.json`): ask the author for one decision per
  point. Do not fill it in yourself from the diff; you may show the author
  which diff hunks seem to match which point and let them confirm. Start
  from the template, which has one empty entry per point id:
  `python3 scripts/split_points.py reviews.txt --changes-template changes.json`.

```json
{"manuscript": "revised.tex",
 "decisions": {
  "R1.2": {"status": "done", "confirmed": true,
           "location": {"file": "revised.tex", "lines": [52, 52]},
           "what": "We added the recovery rate, gamma = 0.25 per day, to the parameter table."},
  "R2.3": {"status": "partial", "confirmed": true, "location": {...},
           "what": "...", "not_done": "what was not changed, and why"},
  "R2.4": {"status": "declined", "reason": "the author's reason"},
  "R1.0": {"status": "noted", "reply": "reply when no change is needed"},
  "R1.3": {"status": "planned", "what": "change not made yet"}}}
```

Line numbers refer to the revised manuscript. Field by field:

| Field | Needed for | Meaning |
|---|---|---|
| `status` | every point | `done`, `partial`, `declined`, `noted` or `planned`. Empty means no decision yet; the letter shows a placeholder. |
| `confirmed` | `done`, `partial` | `true` only once the author has checked that the change is in the revised file. Anything else keeps the point open. |
| `location` | `done`, `partial` | `{"file": "revised.tex", "lines": [a, b]}` or `{"file": ..., "line": n}`, in the revised file. The file name must match the one in the diff (`b/` prefixes are removed). |
| `what` | `done`, `partial` | The author's description of the change, copied into the letter word for word. |
| `not_done` | `partial` | What was not changed, and why. |
| `reason` | `declined` | The author's reason, copied word for word. |
| `reply` | `noted` | The author's reply, copied word for word. |
| `_point`, `_field_guide`, other keys starting with `_` | - | Ignored; the template uses them for orientation. |

### 2. Split the reviews

```bash
python3 scripts/split_points.py reviews.txt
```

Exit code 0 means every line of review text belongs to a point. Fix
uncovered lines or duplicate numbers with the author before continuing.
Points that bundle several requests stay as one point; the response must
answer each part.

### 3. Build the matrix and the draft

```bash
python3 scripts/build_response.py reviews.txt changes.json --diff revision.diff --out response/
```

For each point the letter quotes the reviewer verbatim and then gives:

| Change log | Letter |
|---|---|
| `done`, confirmed, location changed by the diff | the author's `what`, then `*Location:* file, lines a-b` |
| `partial`, same conditions | as above, plus `*Not changed:*` and the author's `not_done` |
| `declined` with a reason | the author's reason |
| `noted` with a reply | the author's reply |
| `done` but not confirmed | `[AUTHOR INPUT NEEDED: ... confirm that it was made ...]` |
| location not changed by the diff | `[AUTHOR INPUT NEEDED: ... the diff changes none of those lines ...]` |
| `planned` | `[AUTHOR INPUT NEEDED: ... planned, not made ...]` |
| no entry, or empty `status` | `[AUTHOR INPUT NEEDED: no decision ...]` (for a literature request: "this Skill suggests none") |
| `done`/`partial`, confirmed, but **no diff given** | `[AUTHOR INPUT NEEDED: UNVERIFIED ...]` first, then the author's text and location; plus an **UNVERIFIED DRAFT - NOT READY TO SEND** banner at the top of the letter that names these points |

`consistency.md` lists the open items and every change in the diff that no
change-log entry mentions (blank and `%` comment lines are ignored). Show
both to the author: an unmentioned change is often something the reviewers
should be told about.

Exit code 3 means the draft has open items and is not ready to send; 0
means none remain. The last line (on stderr) always says how many points
and open items there are, how many are UNVERIFIED, and where the files
are. Without a diff, every change written as made is an open item, so a
letter built without a diff is never ready to send.

### 4. Resolve open items with the author

Go through the open items one by one. Update `changes.json` with what the
author tells you, then rebuild. Do not resolve an item by editing the letter
around the change log.

### 5. Check the letter

Run the checker on the generated letter and again after any editing:

```bash
python3 scripts/check_response.py response/letter.md reviews.txt changes.json --diff revision.diff
```

It fails (exit 1) if:
- a point is missing, duplicated, or its quote differs from the reviews (C1);
- a change is written as made without confirmation, outside the diff, or
  with a location that does not match the change log, or added text uses
  change-claim wording ("we added", "has been revised", "the manuscript now
  ...") for a point that is not confirmed as made (C2);
- a number is not in the reviewer's text or the author's text (C3);
- added text contains a DOI, URL, `\cite` or author-year citation (C4);
- added text contains flattery, or "thank" more than once (C5).

Exit 3 means valid, but open items or unverified claims remain; 0 valid
with none. Without `--diff`, every `*Location:*` line is reported as an
unverified claim and the exit code is 3, even if someone deleted the
UNVERIFIED marks by hand. The last line printed is a one-line summary
(counts and what the exit code means). Do not present a letter that fails.

### 6. Present

Give the author the matrix, the letter and the consistency report, and
list the open items at the top of your reply. Say plainly that the letter
is not ready to send while any `[AUTHOR INPUT NEEDED]` remains.

## Limits

- The diff check is about lines, not meaning: it confirms that the claimed
  lines were changed, not that the change does what the author says.
- Without a diff, confirmed changes are shown on the author's word alone,
  and only behind UNVERIFIED marks; the letter is not ready to send until
  it is built and checked with a diff.
- The checker recognises common change-claim phrasings, number formats and
  citation styles; unusual wording can pass it. It is a safeguard, not a
  proof.
- Splitting relies on numbered comments; reports in free prose need to be
  numbered with the author first.
- Tone beyond flattery and repeated thanks (defensiveness, for example) is
  not checked automatically.
