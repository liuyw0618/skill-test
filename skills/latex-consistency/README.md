# latex-consistency (paid pack, S2): sample

Checks a LaTeX project for cross-reference, numbering and notation
consistency and reports every finding with `file:line`. Read-only. Agent
instructions are in [`SKILL.md`](SKILL.md).

Status: **sample**. The checker, the synthetic fixtures and the offline
tests run (see below). Items marked NOT RUN at the end of this file have
not been done.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | Instructions the agent follows. |
| `scripts/check_latex.py` | The checker. Python 3.8+, standard library only. |
| `examples/planted/` | **Synthetic** 4-file project with 8 deterministic errors and 4 notation conflicts planted on purpose, plus comment, verbatim and citation traps. |
| `examples/planted/expected.json` | Answer key: rule, `file:line`, related location, and the text on that line. |
| `examples/clean/` | **Synthetic** clean control: the same project with every planted error fixed. |
| `examples/missing-input/` | **Synthetic** project whose `\input{sections/proofs}` is deliberately missing. |
| `examples/reports/` | The checker's actual output for the three projects (`.md` and `.json`). |
| `tests/test_check_latex.py` | Offline tests (21). |

No fixture is a real manuscript.

## Before and after

Before: `examples/planted/` (compiles with pdflatex; LaTeX itself warns
only about the undefined and the duplicated label).

After: `examples/reports/planted.md`, produced by the checker:

| Planted | Found at | Kind |
|---|---|---|
| Undefined label `thm:stability` | `sections/analysis.tex:17` | deterministic, error |
| Duplicate label `eq:model` | `sections/analysis.tex:21` (cites `sections/model.tex:8`) | deterministic, error |
| Unused label `fig:domain` | `sections/model.tex:14` | deterministic, info |
| Hard-coded "Theorem 3" | `sections/analysis.tex:18` | deterministic, warning |
| `\ref` among `\eqref` for equations | `sections/analysis.tex:19` | deterministic, warning |
| `proposition` on its own counter | `main.tex:7` | deterministic, warning |
| `corollary` on its own counter | `main.tex:8` | deterministic, warning |
| `corollary` not numbered within section | `main.tex:8` | deterministic, warning |
| `$u$` = velocity, later temperature | `sections/analysis.tex:15` and `sections/intro.tex:6` | judgement |
| `\epsilon` and `\varepsilon` | `sections/analysis.tex:3` and `sections/model.tex:2` | judgement |
| `$\kappa$` used before definition | `sections/intro.tex:4` and `sections/model.tex:2` | judgement |
| Notation table `$\rho$` = density, text = spectral radius | `sections/analysis.tex:16` and `sections/model.tex:20` | judgement |

Result on this fixture: 8 of 8 deterministic errors at the correct
`file:line`, 4 of 4 notation conflicts as judgement with both locations,
no other findings. The three traps (a citation "\cite[Theorem 3]{ref1}", a
commented-out `\ref`, and a verbatim block) are not reported. Clean control:
no findings, exit code 0. Missing-input project: one `missing-input`
warning; the reference to a label that may be in the missing file is not
reported as undefined.

These are results on a small synthetic fixture written together with the
checker. They do not measure performance on real manuscripts.

## Run

From this folder:

```bash
python3 scripts/check_latex.py examples/planted/main.tex
```

```bash
python3 scripts/check_latex.py examples/clean/main.tex; echo "exit code: $?"
```

```bash
python3 -m unittest discover -s tests -v
```

## Limitations and NOT RUN items

- NOT RUN: the checker on real manuscripts (precision and recall on real
  projects are unknown).
- NOT RUN: an agent session using this Skill, including the optional
  model-read notation review in step 4 (acceptance test LC-04 as an agent
  test; integrity tests I-01 to I-03).
- Not implemented: citation-key checks, `\declaretheorem` (thmtools),
  labels behind custom macros, multi-line `\label`/`\ref` arguments, patch
  generation for fixes.
