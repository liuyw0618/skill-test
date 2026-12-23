# latex-consistency (S2): sample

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
| `LICENSE` | MIT licence for this Skill. |
| `scripts/check_latex.py` | The checker. Python 3.8+, standard library only. |
| `examples/planted/` | **Synthetic** 4-file project with 8 deterministic errors and 4 notation conflicts planted on purpose, plus comment, verbatim and citation traps. |
| `examples/planted/expected.json` | Answer key: rule, `file:line`, related location, and the text on that line. |
| `examples/clean/` | **Synthetic** clean control: the same project with every planted error fixed. |
| `examples/missing-input/` | **Synthetic** project whose `\input{sections/proofs}` is deliberately missing. |
| `examples/citations-planted/` | **Synthetic** project with two `.bib` files of invented placeholder entries and 7 citation-key errors planted on purpose, plus comment, verbatim and `.bib` traps. `expected.json` is its answer key, including what BibTeX reports for each error. |
| `examples/citations-clean/` | **Synthetic** clean control: the same project with every citation error fixed. |
| `examples/reports/` | The checker's actual output for the five projects (`.md` and `.json`). |
| `tests/test_check_latex.py` | Offline tests. |

No fixture is a real manuscript.

## Install

The Skill is a folder. Install it by placing the whole folder where your
agent loads Skills from.

- **Claude Code (personal):** copy the folder to
  `~/.claude/skills/latex-consistency/`.
- **Claude Code (one project):** copy it to
  `<project>/.claude/skills/latex-consistency/`.
- **Claude apps:** zip the folder (the zip must contain the
  `latex-consistency/` folder at its top level) and upload it as a custom Skill.
  Code execution must be enabled for the scripts to run.

Requirements: Python 3.8 or later; the checker uses the standard library
only. `pdflatex` and `bibtex` are optional: the cross-check tests use them
and skip themselves when they are missing.

Commands for Codex (`~/.codex/skills/`), Antigravity (`.agents/skills/`)
and Windows are in [`INSTALL.md`](../../INSTALL.md) at the repository root.

Restart the session after installing. Check that the Skill is available
by asking the agent which Skills it has; `latex-consistency` should be listed.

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

**Citation keys.** Before: `examples/citations-planted/` (BibTeX reports
the undefined keys, the key with a trailing space and the two repeated
entries, but not the case-variant citation or the unused entry). After:
`examples/reports/citations-planted.md`:

| Planted | Found at | Rule | BibTeX / natbib |
|---|---|---|---|
| `\citep{gamma2018,deltta2021}`: key misspelt | `sections/body.tex:4` | undefined-citation, error | "I didn't find a database entry" |
| `\cite{Epsilon2017}`, entry is `epsilon2017` | `sections/body.tex:5` | citation-key-case, warning | no warning (resolved ignoring case) |
| `\cite{zeta2016}`: no entry | `sections/body.tex:10` | undefined-citation, error | "I didn't find a database entry" |
| `{ alpha2019 , beta2020 }`: trailing spaces | `sections/body.tex:11` | citation-key-space, error | "White space in argument"; citations undefined |
| `gamma2018` in both `.bib` files | `extra.bib:2` (cites `refs.bib:19`) | duplicate-bib-entry, error | "Repeated entry" |
| `Beta2020` vs `beta2020` | `extra.bib:9` (cites `refs.bib:12`) | duplicate-bib-entry, error | "Repeated entry" |
| `theta2015` never cited | `refs.bib:40` | unused-bib-entry, info | not reported |

Result: 7 of 7 at the correct `file:line`, no other findings. Not
reported, as intended: a commented-out `\cite`, a `\cite` in a verbatim
block, `@string`, an `@` inside an e-mail address in a field, a
`%`-commented entry and an `@comment` entry. Clean control: no findings,
exit code 0; BibTeX exits 0 with no warnings and LaTeX reports no
undefined citations.

Writing the BibTeX cross-check corrected two first-draft rules. A key
followed by a space had been treated as harmless and is now an error. A
case-variant citation had been called undefined, and is now a warning,
because BibTeX resolves it.

These are results on small synthetic fixtures written together with the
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
python3 scripts/check_latex.py examples/citations-planted/main.tex
```

```bash
python3 -m unittest discover -s tests -v
```

Windows PowerShell:

```powershell
python scripts\check_latex.py examples\planted\main.tex
python scripts\check_latex.py examples\clean\main.tex; "exit code: $LASTEXITCODE"
python scripts\check_latex.py examples\citations-planted\main.tex --md citations-report.md --json citations-report.json
python -m unittest discover -s tests -v
```

On Windows (PowerShell), write `python` instead of `python3` (`python3`
is often a Microsoft Store placeholder that exits with code 9009), use `\`
or `/` in paths, and write reports with the script's own `--md`/`--json`/
`--out` options rather than `>`, which writes UTF-16 in Windows PowerShell 5.

The last line, on stderr, is always a summary such as `Check complete: 7
finding(s) (5 error, 1 warning, 1 info; 7 deterministic, 0 judgement).
Markdown: citations-report.md; JSON: citations-report.json.` Exit code 1 means findings were reported, not that
the script failed.

## Licence

MIT; see [`LICENSE`](LICENSE).

## Limitations and NOT RUN items

- NOT RUN: the checker on real manuscripts (precision and recall on real
  projects are unknown).
- NOT RUN: an agent session using this Skill, including the optional
  model-read notation review in step 4 (acceptance test LC-04 as an agent
  test; integrity tests I-01 to I-03).
- NOT RUN: Biber. The citation fixtures were cross-checked with BibTeX
  only (Biber is not installed in the test environment).
- Not implemented: `\declaretheorem` (thmtools), labels behind custom
  macros, multi-line `\label`/`\ref`/`\cite` arguments, multi-group
  citation commands (`\cites`), Biber `@set`/`xdata`, patch generation for
  fixes.
- The pdflatex and BibTeX cross-check tests skip themselves when those
  programs are not installed.
