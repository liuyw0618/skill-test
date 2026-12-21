# LaTeX consistency report

- Main file: `main.tex`; files read: `main.tex`, `sections/body.tex`
- Findings: 1 deterministic, 0 judgement
- Tool: check_latex.py 0.1.0 (read-only; no file was modified)

- Missing included files: `sections/proofs` (main.tex:9)

## Deterministic findings

| Location | Severity | Rule | Finding |
|---|---|---|---|
| `main.tex:9` | warning | missing-input | included file 'sections/proofs' was not found; undefined-label and unused-label checks are suppressed because it may define or use labels (references not resolved in the files read: lem:aux) |

## Judgement findings (confirm by reading)

None.

## Limits

- This report checks cross-references, numbering declarations and notation consistency. It does not check whether any mathematics is correct.
- Judgement findings are heuristic candidates; confirm each by reading both locations.
- Not checked: citation keys, labels created by custom macros, \declaretheorem (thmtools), and files that could not be found.
