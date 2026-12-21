# Manuscript scan

- Manuscript: `main.tex`; files read: `main.tex` (102 lines)
- 4 deterministic finding(s), 3 candidate(s) for judgement
- Tool: scan_manuscript.py 0.1.0 (read-only)

## Deterministic findings

| Location | Axis | Rule | Finding | Quote |
|---|---|---|---|---|
| `main.tex:17` | A4 Claim calibration | claim-number-not-in-body | '42\%' is stated in the abstract but the number 42 appears nowhere in the body of the paper; check it against the results | 42\% relative to the full compartmental model, while running 15 times |
| `main.tex:63` | A3 Evidence and reproducibility | stochastic-without-seed | 'Monte Carlo' describes a random or Monte Carlo method, but no random seed is mentioned anywhere in the manuscript | noise. Forecast skill is assessed with a Monte Carlo ensemble of 200 runs, |
| `main.tex:81` | A6 Presentation | float-not-referenced | figure 'fig:sensitivity' is never referenced in the text | \label{fig:sensitivity} |
| `main.tex` (whole manuscript) | A3 Evidence and reproducibility | no-availability-statement | no data or code availability statement was found | searched the whole manuscript for: data/code/software availability, available at/from/on/in, github.com, gitlab.com, zenodo, osf.io, doi.org/, supplementary code/data/material |

## Candidates for judgement (not problems by themselves)

| Location | Axis | Rule | Finding | Quote |
|---|---|---|---|---|
| `main.tex:93` | A4 Claim calibration | strong-claim-wording | 'proves' in the conclusions: check that the results support a claim this strong (candidate for judgement, not a problem by itself) | accurately and 15 times faster than the full model. This proves that the |
| `main.tex:94` | A4 Claim calibration | strong-claim-wording | 'optimal' in the conclusions: check that the results support a claim this strong (candidate for judgement, not a problem by itself) | reduced model is optimal for all seasonal epidemics and should replace |
| `main.tex:94` | A4 Claim calibration | strong-claim-wording | 'for all' in the conclusions: check that the results support a claim this strong (candidate for judgement, not a problem by itself) | reduced model is optimal for all seasonal epidemics and should replace |

## Limits

- These are pattern checks. They do not judge whether the science is sound, and a clean scan does not mean the paper has no problems.
- Only the LaTeX source is read; figures, data and code are not.
