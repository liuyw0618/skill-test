# LaTeX consistency report

- Main file: `main.tex`; files read: `main.tex`, `sections/body.tex`
- Findings: 1 deterministic, 0 judgement
- Tool: check_latex.py 0.2.0 (read-only; no file was modified)

- Missing included files: `sections/proofs` (main.tex:9)

## Deterministic findings

| Location | Severity | Rule | Finding |
|---|---|---|---|
| `main.tex:9` | warning | missing-input | included file 'sections/proofs' was not found; undefined-label, unused-label, undefined-citation and unused-bib-entry checks are suppressed because it may define or use labels and citations (references not resolved in the files read: lem:aux) |

## Judgement findings (confirm by reading)

None.

## Limits

- This report checks cross-references, numbering declarations and notation consistency. It does not check whether any mathematics is correct.
- Judgement findings are heuristic candidates; confirm each by reading both locations.
- Not checked: labels created by custom macros, \declaretheorem (thmtools), multi-key citation commands such as \cites, whether a cited work exists or supports the text, and files that could not be found.
