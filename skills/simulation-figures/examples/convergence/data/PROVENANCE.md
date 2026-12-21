# Source data provenance

All data in this folder is synthetic. It comes from a logistic ODE solved by
`../generate_source_data.py` and contains no manuscript or third-party data.

| File | Written by | sha256 |
|------|------------|--------|
| `source.csv` | `generate_source_data.py` (Python) | `b37ef83b1b7527e723131eb93725578c0451acb077f1641631b100427db3c7d0` |
| `source.npz` | `generate_source_data.py` (NumPy) | not pinned |
| `source_v7.mat` | `generate_source_data.py` (SciPy `savemat`, MATLAB v7 layout) | not pinned (the header holds a timestamp) |
| `source_v73.mat` | `generate_source_data.py` (h5py, MATLAB v7.3 layout) | not pinned (the header holds a timestamp) |
| `matlab_r2025a_v7.mat` | MATLAB R2025a, from `source.csv`; supplied by the project owner | `6a6af609cafcac389762653460a9d74c0404c378ed2c12718e1ac71b8a2658dd` |
| `matlab_r2025a_v73.mat` | MATLAB R2025a, from `source.csv`; supplied by the project owner | `6a8ba07263515532e6bb7cb0fdd1d9bec5c1f5fc08e4acbe9f743a99ef715c54` |

## The two MATLAB-saved files

The project owner reported that both files were saved by MATLAB R2025a from the
committed `source.csv`. Their headers confirm that MATLAB wrote them on Windows
(`MATLAB 5.0 MAT-file, Platform: PCWIN64` and `MATLAB 7.3 MAT-file, Platform:
PCWIN64`). The MATLAB release number is not stored in the file.

MATLAB laid them out differently from the Python-written files:

- Both hold a single 1-by-1 struct `data` with one field per column
  (`method`, `n_steps`, `h`, `error`, `status`). The Python-written files use
  one top-level variable per column.
- Text columns are cell arrays of character vectors. In v7.3 these are object
  references into `#refs#`.
- `n_steps` is `uint16` in the v7 file and `double` in the v7.3 file.
- The two diverged runs are stored as `NaN` in `error`.

`load_data.py` reads both files. The tests in
`tests/test_simulation_figures.py` (`TestMatlabSavedFixtures`) check the
following:

- Every value is bit-for-bit equal to `source.csv`, with `NaN` at the same
  rows.
- The independent recomputation gives exactly the same table numbers as from
  the CSV.
- A build from either file gives the committed table, figure, caption and
  value record. The only difference is the `% Source:` comment in
  `table.tex`, which names the input file.

Do not edit these files. A test checks their sha256 hashes against this table.
