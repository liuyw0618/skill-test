# Reference verification report

- Input: `demo.bib`
- Entries checked: 8
- Checked at (UTC): 2026-12-20T10:32:52Z
- Tool: verify_refs.py 0.2.0 (sources: doi.org, Crossref REST API)

## Summary

**Retracted or withdrawn: 1** (`wakefield1998`). Read the notice before citing; the metadata status below only says that the citation matches the registry record.

| Status | Count |
|---|---|
| DOI_NOT_FOUND | 1 |
| MISMATCH | 2 |
| NOT_FOUND | 1 |
| UNCHECKED | 0 |
| MATCHED | 1 |
| VERIFIED | 3 |
| Entries with retraction/correction notices | 1 |

## Entries needing attention

### `wakefield1998` - RETRACTED (metadata: VERIFIED) (correction)

- Cited: Wakefield, A. J.; Murch, S. H.; Anthony, A. et al. (1998). *Ileal-lymphoid-nodular hyperplasia, non-specific colitis, and pervasive developmental disorder in children*. DOI: 10.1016/S0140-6736(97)11096-0
- Registry (crossref): AJ Wakefield (1998). *RETRACTED: Ileal-lymphoid-nodular hyperplasia, non-specific colitis, and pervasive developmental disorder in children*. The Lancet. DOI: 10.1016/s0140-6736(97)11096-0
- **Notice: correction** (2004) - notice DOI 10.1016/s0140-6736(04)15715-2 - source: retraction-watch
- **Notice: retracted** (2010) - notice DOI 10.1016/s0140-6736(10)60175-4 - source: retraction-watch

### `li2021fractional` - DOI_NOT_FOUND

- Cited: Li, Wei; Chen, Hao (2021). *A Spectral Galerkin Method for Fractional Reaction-Diffusion Systems on Irregular Domains*. DOI: 10.1016/j.jcp.2021.999999
- Reason: doi.org reports that this DOI does not exist

### `hinton2015speech` - MISMATCH

- Cited: Hinton, Geoffrey; Deng, Li; Yu, Dong (2015). *Deep Belief Networks for Large-Vocabulary Speech Recognition*. DOI: 10.1038/nature14539
- Registry (crossref): Yann LeCun (2015). *Deep learning*. Nature. DOI: 10.1038/nature14539
- Disagreement: title similarity 0.301 (threshold 0.9); first author 'hinton' vs 'lecun'
- Reason: DOI resolves to a record whose title, first_author disagree(s) with the citation

### `shannon1949wrongyear` - MISMATCH

- Cited: Shannon, C. E. (1949). *A Mathematical Theory of Communication*. DOI: 10.1002/j.1538-7305.1948.tb01338.x
- Registry (crossref): C. E. Shannon (1948/2013). *A Mathematical Theory of Communication*. Bell System Technical Journal. DOI: 10.1002/j.1538-7305.1948.tb01338.x
- Disagreement: year 1949 vs 1948/2013
- Reason: DOI resolves to a record whose year disagree(s) with the citation

### `zhang2019adaptive` - NOT_FOUND

- Cited: Zhang, Wei; Morrison, Kathleen; Okafor, Chinedu (2019). *Adaptive Multiscale Surrogate Models for Stochastic Epidemic Simulation on Heterogeneous Contact Networks*. DOI: none
- Closest registry candidate (not a match; its DOI is left out on purpose so that it is not copied into a .bib file): (no author) (n.d.). *Dynamic models of epidemic spread on adaptive networks*.
- Disagreement: title similarity 0.478 (threshold 0.9); first author 'zhang' vs 'szabosolticzky'
- Reason: no Crossref record matched title, first author and year; not proof of fabrication (books, theses, reports and many older works have no DOI) - check the original source

## All entries

| ID | Status | Title similarity | Flags | Registry DOI |
|---|---|---|---|---|
| `he2016resnet` | VERIFIED | 1.0 |  | 10.1109/cvpr.2016.90 |
| `hochreiter1997lstm` | MATCHED | 1.0 |  | 10.1162/neco.1997.9.8.1735 |
| `wakefield1998` | RETRACTED (metadata: VERIFIED) | 1.0 | correction, retracted | 10.1016/s0140-6736(97)11096-0 |
| `shannon1948` | VERIFIED | 1.0 |  | 10.1002/j.1538-7305.1948.tb01338.x |
| `hinton2015speech` | MISMATCH | 0.301 |  | 10.1038/nature14539 |
| `shannon1949wrongyear` | MISMATCH | 1.0 |  | 10.1002/j.1538-7305.1948.tb01338.x |
| `li2021fractional` | DOI_NOT_FOUND |  |  |  |
| `zhang2019adaptive` | NOT_FOUND | 0.478 |  |  |

## How to read this report

- VERIFIED and MATCHED mean the bibliographic metadata agrees with a registry record. They do not mean the source supports the claim it is cited for; that still requires reading the source.
- NOT_FOUND means no DOI-registered record matched. It is not proof that the reference is fabricated.
- UNCHECKED means the entry was not checked. Do not treat it as verified.
- RETRACTED or WITHDRAWN is shown before the metadata status: the citation can match the registry record exactly and still point to a retracted work.
- The Registry DOI column shows only DOIs of records that the citation was checked against. A closest candidate for a NOT_FOUND entry is a different work, so its DOI is not shown.
