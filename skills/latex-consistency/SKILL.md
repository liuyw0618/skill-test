---
name: latex-consistency
description: Check a LaTeX manuscript or thesis for cross-reference, numbering and notation consistency, and report every finding with file:line. It finds undefined, duplicate and unused labels, hard-coded numbers such as "Theorem 3" or "Eq. (2)", mixed \ref/\eqref for equations, and inconsistent theorem counters, and it flags possible notation conflicts (a symbol given two meanings, \epsilon vs \varepsilon, a symbol used before it is defined, a notation table that disagrees with the text) for the author to confirm. Use this whenever someone wants to check, proofread or tidy a .tex project before submission, asks about broken or "??" references, theorem or equation numbering, or notation consistency, even if they only say "can you look over my LaTeX".
license: Research Skills Pack licence - personal and research use; no redistribution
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
- It does not add or suggest citations.

If asked for one of these, say in one sentence that it is outside the Skill
and continue with the check.

## Workflow

### 1. Find the main file

Ask for, or locate, the file with `\documentclass`. Make sure the whole
project folder is available: included files that are missing change the
results (see step 3).

### 2. Run the checker

```bash
python3 scripts/check_latex.py path/to/main.tex --md /tmp/report.md --json /tmp/report.json
```

Python 3.8+, standard library only. The script is read-only and refuses to
write a report into the project folder. Exit code 0 means no findings, 1
means findings, 2 means bad input.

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

Judgement rules (heuristic; always confirm by reading):

| Rule | What it suggests |
|---|---|
| `notation-redefined` | A symbol is defined twice with different meanings. |
| `notation-table-conflict` | The notation table and the text give a symbol different meanings. |
| `notation-variant` | Two macros that may denote one quantity (`\epsilon`/`\varepsilon`, `\mathbf{x}`/`\boldsymbol{x}`). |
| `notation-used-before-defined` | A symbol appears in mathematics before the paragraph that defines it. |

Comments, `verbatim`-like environments and `\verb` are ignored.

### 3. Handle missing files

If the report contains `missing-input`, undefined-label and unused-label
findings were suppressed on purpose, because the missing file may define or
use those labels. Tell the user which file is missing and ask for it rather
than guessing.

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
- Citation keys are not checked.
- The notation rules recognise definitions phrased as "let $x$ denote",
  "$x$ denotes / is the / stands for", "we denote ... by $x$", and notation
  tables with rows "$x$ & meaning". Other phrasings are missed; that is why
  step 4 exists.
- Multi-line `\label{...}` or `\ref{...}` arguments are not supported.
