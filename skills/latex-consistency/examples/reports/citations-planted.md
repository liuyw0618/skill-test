# LaTeX consistency report

- Main file: `main.tex`; files read: `main.tex`, `sections/body.tex`
- Findings: 7 deterministic, 0 judgement
- Tool: check_latex.py 0.2.0 (read-only; no file was modified)

## Deterministic findings

| Location | Severity | Rule | Finding |
|---|---|---|---|
| `sections/body.tex:4` | error | undefined-citation | \citep{deltta2021} cites a key with no bibliography entry |
| `sections/body.tex:10` | error | undefined-citation | \cite{zeta2016} cites a key with no bibliography entry |
| `sections/body.tex:11` | error | citation-key-space | \citep{...}: keys 'alpha2019', 'beta2020' are followed by a space; LaTeX keeps the space as part of the key, so the citation is undefined (BibTeX: 'White space in argument') |
| `extra.bib:2` | error | duplicate-bib-entry | bibliography key 'gamma2018' is defined more than once; first entry at refs.bib:19 |
| `extra.bib:9` | error | duplicate-bib-entry | bibliography key 'Beta2020' differs only in letter case from 'beta2020' at refs.bib:12; BibTeX reports this as a repeated entry (Biber treats them as different keys) |
| `sections/body.tex:5` | warning | citation-key-case | \cite{Epsilon2017} matches the entry 'epsilon2017' only if letter case is ignored; BibTeX accepts this, Biber reports the citation as undefined |
| `refs.bib:40` | info | unused-bib-entry | bibliography entry 'theta2015' is never cited |

## Judgement findings (confirm by reading)

None.

## Limits

- This report checks cross-references, numbering declarations and notation consistency. It does not check whether any mathematics is correct.
- Judgement findings are heuristic candidates; confirm each by reading both locations.
- Not checked: labels created by custom macros, \declaretheorem (thmtools), multi-key citation commands such as \cites, whether a cited work exists or supports the text, and files that could not be found.
