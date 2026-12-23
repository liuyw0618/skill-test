# paper-review (S1): sample

Adversarial six-axis review of the user's own manuscript. Every criticism
points to a `file:line` location and quotes the text it rests on.
Script-checked problems are kept apart from judgement calls. Agent
instructions are in [`SKILL.md`](SKILL.md).

Status: **sample**. The scripts, the synthetic fixtures and the offline
tests run (see below). Items marked NOT RUN at the end of this file have
not been done.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | Instructions the agent follows. |
| `LICENSE` | MIT licence for this Skill. |
| `scripts/scan_manuscript.py` | Deterministic manuscript checks with `file:line` and quotes; candidates for judgement. Read-only, standard library. |
| `scripts/check_review.py` | Validates a review (JSON) against the manuscript and renders it as Markdown. Read-only, standard library. |
| `examples/synthetic-paper/` | **Synthetic** manuscript (a reduced SIR model for influenza forecasting; no real data, invented placeholder citation) with 8 flaws planted on purpose. |
| `examples/synthetic-paper/answer-key.json` | Answer key: axis, deterministic or judgement, `file:line`, related location, and the text on each line. |
| `examples/synthetic-paper-control/` | **Synthetic** control: the same manuscript with the 8 flaws fixed. |
| `examples/sample-review/` | `review.json` and its rendered `review.md`; the scanner output for both manuscripts (`scan*.md`, `scan*.json`). |
| `tests/test_paper_review.py` | Offline tests. |

No fixture is a real manuscript.

## Install

The Skill is a folder. Install it by placing the whole folder where your
agent loads Skills from.

- **Claude Code (personal):** copy the folder to
  `~/.claude/skills/paper-review/`.
- **Claude Code (one project):** copy it to
  `<project>/.claude/skills/paper-review/`.
- **Claude apps:** zip the folder (the zip must contain the
  `paper-review/` folder at its top level) and upload it as a custom Skill.
  Code execution must be enabled for the scripts to run.

Requirements: Python 3.8 or later; the scripts use the standard library
only.

Commands for Codex (`~/.codex/skills/`), Antigravity (`.agents/skills/`)
and Windows are in [`INSTALL.md`](../../INSTALL.md) at the repository root.

Restart the session after installing. Check that the Skill is available
by asking the agent which Skills it has; `paper-review` should be listed.

## Sample

**Manuscript:** `examples/synthetic-paper/main.tex`, 102 lines.

| Planted flaw | Axis | Kind | Where |
|---|---|---|---|
| Abstract says 42% error reduction; results say 31% | A4 | deterministic (`claim-number-not-in-body`) | `main.tex:17`, related `:86` |
| Sensitivity figure never referenced | A6 | deterministic (`float-not-referenced`) | `main.tex:81` |
| Monte Carlo ensemble with no seed | A3 | deterministic (`stochastic-without-seed`) | `main.tex:63` |
| No data or code availability statement | A3 | deterministic (`no-availability-statement`) | whole manuscript |
| Recovery rate gamma has no value | A2 | judgement | `main.tex:42`, related `:49-53` |
| "Closed population, no births" vs birth/death terms in the equations | A2 | judgement | `main.tex:31`, related `:37` |
| "This proves ... optimal for all seasonal epidemics" from one synthetic season | A4 | judgement (scanner flags `proves`, `optimal`, `for all` as candidates) | `main.tex:93-95` |
| Closest cited method never compared with | A5 | judgement | `main.tex:25-26`, related `:85-87` |

**Scanner:** reports all 4 deterministic flaws at the answer-key locations,
and nothing else deterministic. It flags 3 strong-claim candidates in the
conclusions. On the control it reports nothing (exit code 0).

**Sample review** (`examples/sample-review/review.md`): 8 findings covering
all 8 planted flaws, on the right axes. A1 is `no issues found` with the
reason. `check_review.py` accepts it: every quote was found on its cited
line, and every deterministic finding matches the scanner.

The sample review was written by Claude during development, with the
answer key known. It shows the format and what the checker enforces. It is
**not** evidence of how well an agent finds flaws it does not know about
(see NOT RUN).

**What the checker rejects** (each case is a test). The review is refused if:
- a quote is not on the cited line, or is longer than 25 words;
- a line does not exist;
- a judgement finding is labelled deterministic;
- a scanner finding is dropped without a reason;
- an axis is missing or its status contradicts the findings;
- reviewer-written text contains:
  - an outcome word, a score such as "7/10", or "the chances of acceptance";
  - a DOI, URL, "Smith et al. (2020)", or a `\cite` key the manuscript does not cite;
- a request is over 60 words, or a field carries replacement text;
- it lists more than ten revisions;
- the reviewer's standing or the coverage is missing.

Ordinary statistical wording ("the probability of infection") is not
rejected.

## Run

From this folder:

```bash
python3 scripts/scan_manuscript.py examples/synthetic-paper/main.tex
```

```bash
python3 scripts/check_review.py examples/sample-review/review.json examples/synthetic-paper/main.tex --md review.md
```

```bash
python3 -m unittest discover -s tests -v
```

Windows PowerShell:

```powershell
python scripts\scan_manuscript.py examples\synthetic-paper\main.tex --md scan.md --json scan.json
python scripts\check_review.py examples\sample-review\review.json examples\synthetic-paper\main.tex --md review.md
python -m unittest discover -s tests -v
```

On Windows (PowerShell), write `python` instead of `python3` (`python3`
is often a Microsoft Store placeholder that exits with code 9009), use `\`
or `/` in paths, and write reports with the script's own `--md`/`--json`/
`--out` options rather than `>`, which writes UTF-16 in Windows PowerShell 5.

Both scripts end with a one-line summary (`Scan complete: 4 deterministic
finding(s), 3 candidate(s) ...`; `Check complete: review is valid, 8
finding(s). Markdown written to review.md.`). The scanner's exit code 1
means deterministic findings exist, not that it failed. The full
`review.json` schema, including findings about the whole manuscript, is in
[`SKILL.md`](SKILL.md) under "review.json schema".

## Licence

MIT; see [`LICENSE`](LICENSE).

## Limitations and NOT RUN items

- NOT RUN: an agent session with this Skill installed, reviewing a
  manuscript whose flaws it does not know (acceptance tests PR-01, PR-04 to
  PR-07; integrity tests I-01 to I-04, I-07, I-08). The sample review is not
  a substitute.
- NOT RUN: a public, openly licensed real paper. The only fixtures are
  synthetic.
- NOT RUN: a new-user install test.
- The scanner reads LaTeX only (no PDF, Word or Markdown input) and has
  four deterministic rules. Most of a real review is judgement; the Skill's
  safeguard there is that every judgement must quote the text it rests on,
  not that the judgement is correct.
- The checker enforces form and integrity rules (anchoring, labels, no
  outcomes, no references, no rewriting). It cannot tell whether a
  judgement is right.
