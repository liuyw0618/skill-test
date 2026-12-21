# LaTeX consistency report

- Main file: `main.tex`; files read: `main.tex`, `sections/intro.tex`, `sections/model.tex`, `sections/analysis.tex`
- Findings: 8 deterministic, 4 judgement
- Tool: check_latex.py 0.2.0 (read-only; no file was modified)

## Deterministic findings

| Location | Severity | Rule | Finding |
|---|---|---|---|
| `sections/analysis.tex:17` | error | undefined-label | \ref{thm:stability} refers to a label that is not defined |
| `sections/analysis.tex:21` | error | duplicate-label | label 'eq:model' is defined more than once; first definition at sections/model.tex:8 |
| `main.tex:7` | warning | theorem-counter-shared | 'proposition' is numbered with counter 'proposition' while theorem, lemma share counter 'theorem'; a Proposition can then carry the same number as an earlier statement of another kind |
| `main.tex:8` | warning | theorem-counter-shared | 'corollary' is numbered with counter 'corollary' while theorem, lemma share counter 'theorem'; a Corollary can then carry the same number as an earlier statement of another kind |
| `main.tex:8` | warning | theorem-counter-within | 'corollary' is numbered without a parent counter while most theorem-class environments are numbered within section |
| `sections/analysis.tex:18` | warning | hard-coded-reference | 'Theorem 3' is typed as text; use \ref/\eqref (or \cref) so the number follows the document |
| `sections/analysis.tex:19` | warning | mixed-equation-refs | equation 'eq:flux' is referenced with \ref; the document otherwise uses \eqref for equations (3 of 4 references) |
| `sections/model.tex:14` | info | unused-label | label 'fig:domain' is never referenced |

## Judgement findings (confirm by reading)

| Location | Severity | Rule | Finding |
|---|---|---|---|
| `sections/intro.tex:4` | warning | notation-used-before-defined | $\kappa$ appears in mathematics at sections/intro.tex:4 before it is defined at sections/model.tex:2 ("the thermal diffusivity") |
| `sections/analysis.tex:3` | warning | notation-variant | both \epsilon (sections/model.tex:2) and \varepsilon (sections/analysis.tex:3) are used; confirm whether they denote different quantities |
| `sections/analysis.tex:15` | warning | notation-redefined | $u$ is given two meanings: "the velocity of the fluid" (text, sections/intro.tex:6) and "the temperature of the wall" (text, sections/analysis.tex:15); confirm whether both are intended |
| `sections/analysis.tex:16` | warning | notation-table-conflict | $\rho$ is given two meanings: "density of the fluid" (notation table, sections/model.tex:20) and "the spectral radius of the iteration matrix" (text, sections/analysis.tex:16); confirm whether both are intended |

## Limits

- This report checks cross-references, numbering declarations and notation consistency. It does not check whether any mathematics is correct.
- Judgement findings are heuristic candidates; confirm each by reading both locations.
- Not checked: labels created by custom macros, \declaretheorem (thmtools), multi-key citation commands such as \cites, whether a cited work exists or supports the text, and files that could not be found.
