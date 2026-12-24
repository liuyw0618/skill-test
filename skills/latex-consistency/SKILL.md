---
name: latex-consistency
description: Check a LaTeX manuscript or thesis for cross-reference, numbering and notation consistency, and report every finding with file:line. It finds undefined, duplicate and unused labels, hard-coded numbers such as "Theorem 3" or "Eq. (2)", mixed \ref/\eqref for equations, inconsistent theorem counters, and citation-key problems (keys cited but missing from the .bib, duplicate or unused bibliography entries, keys broken by a space or letter case), and it flags possible notation conflicts (a symbol given two meanings, \epsilon vs \varepsilon, a symbol used before it is defined, a notation table that disagrees with the text) for the author to confirm. Use this whenever someone wants to check, proofread or tidy a .tex project before submission, asks about broken or "??" references or citations, BibTeX warnings, theorem or equation numbering, or notation consistency, even if they only say "can you look over my LaTeX".
license: MIT
---

# LaTeX consistency check

Find the mechanical inconsistencies in a LaTeX project (references,
numbering, notation) and report each one with its file and line, so the
author can fix them in minutes and spend their attention on the content.

The value is precision: a finding the author can locate and verify at once.
Two rules follow from that. Deterministic findings come from a script, so
the same project always gives the same list. Anything that needs reading
for meaning is labelled `judgement` and cites both places, because only the
author knows whether two uses of a symbol are a conflict.

## What this Skill does not do

- It does not check whether any mathematics, derivation or proof is
  correct, and the report must never suggest that it did.
- It does not edit source files unless the user explicitly asks; even then
  it proposes a patch for the user to apply.
- It does not rewrite or polish prose, translate, or change wording to
  avoid AI detection.
- It does not add or suggest citations, and it does not check whether a
  cited work exists, is correctly described, or supports the text. (The
  source-verification Skill in this pack checks bibliographic metadata.)

If asked for one of these, say in one sentence that it is outside the Skill
and continue with the check.

## Workflow

### 1. Find the main file

Ask for, or locate, the file with `\documentclass`. Make sure the whole
project folder is available: included files that are missing change the
results (see step 3).

### 2. Run the checker

```bash
python3 scripts/check_latex.py path/to/main.tex --md report.md --json report.json
```

Python 3.8+, standard library only. Write the reports to a working folder
outside the project: the script is read-only and refuses to write a report
into the project folder. On Windows, use `python` instead of `python3`
(in PowerShell, `python3` is often a Microsoft Store placeholder that exits
with code 9009). Exit code 0 means no findings, 1 means findings, 2 means
bad input. The last line on stderr is always a one-line summary (counts by
severity, and where the reports went), even when the reports go to files.

Deterministic rules:

| Rule | Severity | What it means |
|---|---|---|
| `undefined-label` | error | `\ref`-like command to a label that is never defined (prints as "??"). |
| `duplicate-label` | error | Same label defined twice; cites the first definition. |
| `unused-label` | info | Label never referenced. Often harmless. |
| `hard-coded-reference` | warning | "Theorem 3", "Eq. (2)", "Section 4" typed as text. Citations of other works ("\cite[Theorem 3]{x}", "Lemma 2 of \cite{x}") are skipped. |
| `mixed-equation-refs` | warning | Equations referenced with both `\eqref` and `\ref`; flags the minority style. |
| `theorem-counter-shared` | warning | Theorem-class environments (theorem, lemma, proposition, corollary, ...) split across different counters. |
| `theorem-counter-within` | warning | Theorem-class environments reset by different units (some per section, some never). |
| `missing-input` | warning | `\input`/`\include`/`\subfile` target not found. |
| `undefined-citation` | error | `\cite`-like key with no entry in the `.bib` files or `\bibitem` list. |
| `citation-key-case` | warning | Cited key matches an entry only if letter case is ignored. BibTeX accepts it; Biber reports the citation as undefined. |
| `citation-key-space` | error | A space before `,` or `}` inside `\cite{...}`. LaTeX keeps it as part of the key, so the citation is undefined (BibTeX: "White space in argument"). |
| `duplicate-bib-entry` | error | Same key defined twice across the `.bib` files or `\bibitem` list, including keys that differ only in letter case (BibTeX: "Repeated entry"); cites the first entry. |
| `unused-bib-entry` | info | Bibliography entry never cited. Suppressed by `\nocite{*}`. |
| `missing-bibliography` | warning | A `.bib` file named by `\bibliography`/`\addbibresource` is not found, or citations exist with no bibliography at all. |

Judgement rules (heuristic; always confirm by reading):

| Rule | What it suggests |
|---|---|
| `notation-redefined` | A symbol is defined twice with different meanings. |
| `notation-table-conflict` | The notation table and the text give a symbol different meanings. |
| `notation-variant` | Two macros that may denote one quantity (`\epsilon`/`\varepsilon`, `\mathbf{x}`/`\boldsymbol{x}`). |
| `notation-used-before-defined` | A symbol appears in mathematics before the paragraph that defines it. |

Comments, `verbatim`-like environments and `\verb` are ignored. Citation
keys are read from `\cite`, `\citep`, `\citet`, `\parencite`, `\textcite`,
`\autocite`, `\footcite`, `\nocite` and related commands, with up to two
optional arguments. In `.bib` files, `@string`, `@preamble` and `@comment`
are not entries, and lines that start with `%` are skipped.

### 3. Handle missing files

If the report contains `missing-input`, undefined-label, unused-label,
undefined-citation and unused-bib-entry findings were suppressed on purpose,
because the missing file may define or use those labels and keys. If it
contains `missing-bibliography` for a `.bib` file, undefined-citation
findings were suppressed for the same reason. Tell the user which file is
missing and ask for it rather than guessing.

### 4. Add your own notation review (optional, judgement only)

The notation rules catch common patterns. You may read the manuscript for
further notation conflicts. Report each one as `judgement`, cite both
locations as `file:line`, quote both uses, and say what the author should
check. Do not report a conflict you cannot point to in the text.

### 5. Report

Present the script's report as it is, then any additional judgement
findings under a separate heading so the user can tell them apart. For each
finding give the location, the rule and the fix in one line, for example
"replace `Theorem 3` with `Theorem~\ref{thm:main}`". Keep the report's
Limits section, including the sentence that the check does not cover
mathematical correctness.

If the user asks for fixes, propose a patch (unified diff) for the
deterministic findings only. Never apply it without an explicit request,
and never change mathematical content.

## Limits

- Labels defined or references made through custom macros (for example a
  `\eqlab` wrapper) are not seen.
- `\declaretheorem` (thmtools) and `\newaliascnt` are not parsed.
- Citation commands that take several key groups (`\cites{a}{b}`,
  `\parencites`) and citation arguments split across lines are not read.
- `.bib` files are found next to the main file (or by `kpsewhich`); Biber
  features such as `@set` and `xdata` are not interpreted, and only BibTeX
  (not Biber) has been run against the fixtures.
- The notation rules recognise definitions phrased as "let $x$ denote",
  "$x$ denotes / is the / stands for", "we denote ... by $x$", and notation
  tables with rows "$x$ & meaning". Other phrasings are missed; that is why
  step 4 exists.
- Multi-line `\label{...}` or `\ref{...}` arguments are not supported.
