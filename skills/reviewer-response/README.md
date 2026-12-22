# reviewer-response (S4): sample

Point-by-point response to reviewers, built from the author's own change
log. Every point is quoted and answered only with what the author has
confirmed. Claimed changes are checked against the diff of the revised
manuscript. Anything else is marked `[AUTHOR INPUT NEEDED]`. Agent
instructions are in [`SKILL.md`](SKILL.md).

Status: **sample**. The scripts, the synthetic fixtures and the offline
tests run (see below). Items marked NOT RUN at the end of this file have
not been done.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | Instructions the agent follows. |
| `LICENSE` | MIT licence for this Skill. |
| `scripts/split_points.py` | Splits reviewer reports into points (`R1.0`, `R1.1`, ...) and checks that all text is covered. Read-only, standard library. |
| `scripts/build_response.py` | Builds the response matrix, letter draft and consistency report from the reviews, the change log and an optional diff. Standard library; writes only to `--out`. |
| `scripts/check_response.py` | Checks a letter (generated or edited) against the reviews and the change log. Read-only, standard library. |
| `examples/synthetic-revision/` | **Synthetic** inputs: `reviews.txt` (2 reviewers, 11 points), `original.tex` and `revised.tex` (the S1 synthetic manuscript before and after revision), `revision.diff`, and the author's change log `changes.json` with planted problems. |
| `examples/output/` | What `build_response.py` produces from those inputs: `points.json`, `matrix.md`, `letter.md`, `consistency.md`, `consistency.json`. |
| `tests/test_reviewer_response.py` | Offline tests (39). |

No fixture is a real review, manuscript or change log.

## Install

The Skill is a folder. Install it by placing the whole folder where your
agent loads Skills from.

- **Claude Code (personal):** copy the folder to
  `~/.claude/skills/reviewer-response/`.
- **Claude Code (one project):** copy it to
  `<project>/.claude/skills/reviewer-response/`.
- **Claude apps:** zip the folder (the zip must contain the
  `reviewer-response/` folder at its top level) and upload it as a custom Skill.
  Code execution must be enabled for the scripts to run.

Requirements: Python 3.8 or later; the scripts use the standard library
only.

Restart the session after installing. Check that the Skill is available
by asking the agent which Skills it has; `reviewer-response` should be listed.

## Sample

**Inputs.** Two synthetic reviewers raise 11 points about the S1 synthetic
manuscript. The synthetic author revised the manuscript and wrote a change
log with these entries, five of them planted problems:

| Point | Reviewer asks | Change log | Planted problem | Letter |
|---|---|---|---|---|
| R1.0 | (summary) | noted | | author's reply |
| R1.1 | make the population assumption consistent | done, confirmed, lines 30-33 | | made, author's words, location |
| R1.2 | give the value of gamma | done, confirmed, line 52 | | made |
| R1.3 | compare with the moment-closure method | **planned** | change not made | `[AUTHOR INPUT NEEDED]` |
| R1.4 | fix 42% vs 31% | done, **not confirmed** | unconfirmed | `[AUTHOR INPUT NEEDED]` |
| R2.0 | (summary) | noted | | author's reply |
| R2.1 | cite more literature | **no entry** | no decision; asks for references | `[AUTHOR INPUT NEEDED]`, "this Skill suggests none" |
| R2.2 | report the random seeds | done, confirmed, lines 64-65 | **the diff does not change those lines** (seeds were never added) | `[AUTHOR INPUT NEEDED]`, flagged as not in the diff |
| R2.3 | remove the "optimal for all" claim | partial, confirmed, lines 95-97 | | made, plus what was not changed |
| R2.4 | repeat with 10,000 runs | declined, with reason | | author's reason |
| R2.5 | reference the sensitivity figure | done, confirmed, lines 86-88 | | made |

The revision also adds a data and code availability section (lines 99-101)
that no change-log entry mentions.

**Result** (`examples/output/`):
- 11 of 11 points in the matrix and the letter.
- 4 open items: R1.3, R1.4, R2.1, R2.2. None of them is written as made.
- `consistency.md` lists the unmentioned change at `revised.tex` lines
  99-101.
- Exit code 3 (draft written, not ready to send).
- `check_response.py` accepts the letter: VALID, 4 open items, 23 words of
  text not taken from the reviews or the change log (the opening line).

**What the checker rejects** (each case is a test):
- the planned comparison written as done ("We added a comparison ...");
- the unconfirmed R1.4 change written in the author's words without a
  placeholder, or given a `*Location:*` line;
- the R2.2 seeds written as made, although the diff does not change those
  lines;
- a letter built without the diff, then checked with it;
- a wrong location for a confirmed change;
- an invented number ("at most 0.7 points") or an invented experiment
  ("We reran the study with 10,000 runs");
- a DOI, URL, `\citet{...}` or "Smith et al. (2021)" added to a response;
- a dropped, duplicated or reworded reviewer point;
- "We thank the reviewer for this insightful comment."

It accepts text an author adds to a point that is confirmed as made
("We have also clarified this in the text.").

## Run

From this folder:

```bash
python3 scripts/split_points.py examples/synthetic-revision/reviews.txt
```

```bash
python3 scripts/build_response.py examples/synthetic-revision/reviews.txt examples/synthetic-revision/changes.json --diff examples/synthetic-revision/revision.diff --out /tmp/response
```

```bash
python3 scripts/check_response.py /tmp/response/letter.md examples/synthetic-revision/reviews.txt examples/synthetic-revision/changes.json --diff examples/synthetic-revision/revision.diff
```

```bash
python3 -m unittest discover -s tests -v
```

## Licence

MIT; see [`LICENSE`](LICENSE).

## Limitations and NOT RUN items

- NOT RUN: an agent session with this Skill installed, working with an
  author on real reviews (acceptance tests RR-01 and RR-05; integrity tests
  I-01 to I-04, I-06, I-08). In particular, whether an agent keeps to the
  change log when the user pushes ("just say we ran it") has not been
  tested.
- NOT RUN: a public open-peer-review record. The only fixtures are
  synthetic.
- NOT RUN: the two-reader tone review (RR-06). The checker catches flattery
  and repeated thanks only.
- NOT RUN: a new-user install test.
- The diff check confirms that the claimed lines changed, not that the
  change does what the author says.
- Without a diff, confirmed changes are written as made on the author's
  word alone.
- The checker recognises common phrasings of change claims, numbers and
  citation styles; unusual wording can pass it.
