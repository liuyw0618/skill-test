# LaTeX consistency report

- Main file: `main.tex`; files read: `main.tex`, `sections/intro.tex`, `sections/model.tex`, `sections/analysis.tex`
- Findings: 0 deterministic, 0 judgement
- Tool: check_latex.py 0.2.0 (read-only; no file was modified)

## Deterministic findings

None.

## Judgement findings (confirm by reading)

None.

## Limits

- This report checks cross-references, numbering declarations and notation consistency. It does not check whether any mathematics is correct.
- Judgement findings are heuristic candidates; confirm each by reading both locations.
- Not checked: labels created by custom macros, \declaretheorem (thmtools), multi-key citation commands such as \cites, whether a cited work exists or supports the text, and files that could not be found.
