#!/usr/bin/env python3
"""Load column-oriented simulation results from .csv, .mat (v7 and v7.3) or .npz.

Every loader returns the same structure: an ordered dict mapping column name
to a one-dimensional NumPy array, plus a list of notes describing what the
loader did (transpositions, character decoding, type conversions). The notes
go into the audit log, so that nothing the loader does is silent.

Supported layouts:

- .csv   Header row with column names, one row per record. Numeric columns
         are parsed as float64; columns that do not parse are kept as text.
         Empty fields are kept as NaN (numeric) or "" (text) and counted in
         the notes; they are never filled in.
- .mat   v7 (and v5/v6): read with scipy.io.loadmat. Each column is either
         a top-level variable or a field of a top-level 1-by-1 struct
         (for example `data.method`, `data.error` after `save(f, 'data')`),
         holding a vector (numeric) or a char matrix / cell array of
         strings (text). Integer classes (uint16, int32, ...) are kept and
         named in the notes.
- .mat   v7.3 (HDF5): read with h5py. Same variables, in MATLAB's
         column-major HDF5 layout (an m-by-1 vector is stored as 1-by-m,
         a char matrix as uint16 codes, a struct as an HDF5 group). Cell
         arrays of strings are read through their object references.

Not supported (the loader stops with an error rather than guessing): struct
arrays, nested structs, MATLAB `table`, `timetable` and `string` objects,
and matrices with more than one row and column.
- .npz   One array per column, numeric or Unicode.

Usage (prints the structure, for step 1 of the Skill's workflow):

    python3 load_data.py path/to/results.mat
"""

from __future__ import annotations

import csv
import hashlib
import sys
from collections import OrderedDict

import numpy as np

MAT73_SIGNATURE = b"MATLAB 7.3 MAT-file"


class DataError(Exception):
    pass


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _as_column(name: str, arr, notes: list) -> np.ndarray:
    a = np.asarray(arr)
    if a.dtype.kind in "US":
        return a.astype(str).ravel()
    if a.ndim > 1:
        if min(a.shape) != 1:
            raise DataError(f"variable '{name}' has shape {a.shape}; only vectors "
                            "can be used as table columns")
        notes.append(f"'{name}': {a.shape} array flattened to a vector")
    return a.ravel()


def load_csv(path: str):
    notes = []
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    if len(rows) < 2:
        raise DataError("CSV needs a header row and at least one data row")
    header = [h.strip() for h in rows[0]]
    body = rows[1:]
    if any(len(r) != len(header) for r in body):
        raise DataError("CSV rows have different numbers of fields")
    cols = OrderedDict()
    for j, name in enumerate(header):
        raw = [r[j].strip() for r in body]
        try:
            vals = np.array([float(x) if x != "" else np.nan for x in raw])
            missing = sum(1 for x in raw if x == "")
            if missing:
                notes.append(f"'{name}': {missing} empty field(s) kept as NaN")
            cols[name] = vals
        except ValueError:
            cols[name] = np.array(raw, dtype=str)
    notes.append("CSV: numeric columns parsed as float64; others kept as text")
    return cols, notes


def _is_mat73(path: str) -> bool:
    with open(path, "rb") as fh:
        head = fh.read(128)
    if head.startswith(MAT73_SIGNATURE):
        return True
    with open(path, "rb") as fh:
        fh.seek(512)
        return fh.read(8) == b"\x89HDF\r\n\x1a\n"


def _add(cols: OrderedDict, name: str, value) -> None:
    if name in cols:
        raise DataError(f"column '{name}' appears twice (as a variable and as a "
                        "struct field, or in two structs)")
    cols[name] = value


def _decode_v7(name: str, val, notes: list) -> np.ndarray:
    if val.dtype == object:  # cell array of strings
        out = []
        for c in val.ravel():
            c = np.asarray(c)
            if c.dtype.kind not in "U" and c.size:
                raise DataError(f"'{name}': cell array holds {c.dtype} values; only "
                                "cell arrays of character vectors are supported")
            out.append(str(c.ravel()[0]).rstrip() if c.size else "")
        notes.append(f"'{name}': cell array decoded to text")
        return np.array(out, dtype=str)
    if val.dtype.kind == "U":
        notes.append(f"'{name}': char matrix decoded to text, trailing blanks removed")
        return np.array([s.rstrip() for s in val.ravel()], dtype=str)
    if val.dtype.kind in "iu":
        notes.append(f"'{name}': MATLAB integer class {val.dtype} kept as integer")
    return _as_column(name, val, notes)


def load_mat_v7(path: str):
    try:
        from scipy.io import loadmat
    except ImportError as exc:
        raise DataError("reading .mat v7 files needs SciPy (pip install scipy)") from exc
    notes = ["MAT v7 read with scipy.io.loadmat (chars_as_strings=True)"]
    raw = loadmat(path, chars_as_strings=True)
    cols = OrderedDict()
    for name, val in raw.items():
        if name.startswith("__"):
            continue
        if val.dtype.names:  # struct
            if val.size != 1:
                raise DataError(f"'{name}' is a {val.shape} struct array; only a 1-by-1 "
                                "struct of column vectors is supported")
            rec = val.ravel()[0]
            notes.append(f"'{name}': 1-by-1 struct; fields read as columns, in "
                         f"stored order: {', '.join(val.dtype.names)}")
            for field in val.dtype.names:
                fval = np.asarray(rec[field])
                if fval.dtype.names:
                    raise DataError(f"'{name}.{field}' is a nested struct; not supported")
                _add(cols, field, _decode_v7(f"{name}.{field}", fval, notes))
        else:
            _add(cols, name, _decode_v7(name, val, notes))
    return cols, notes


def load_mat_v73(path: str):
    try:
        import h5py
    except ImportError as exc:
        raise DataError("reading .mat v7.3 files needs h5py (pip install h5py)") from exc
    notes = ["MAT v7.3 (HDF5) read with h5py; arrays transposed from MATLAB's "
             "column-major layout"]
    cols = OrderedDict()

    def matlab_class(obj) -> str:
        cls = obj.attrs.get("MATLAB_class", b"")
        return cls.decode() if isinstance(cls, bytes) else str(cls)

    def decode_chars(ds) -> list:
        if ds.attrs.get("MATLAB_empty", 0):
            return [""]
        codes = np.asarray(ds).T  # rows x chars
        if codes.ndim == 1:
            codes = codes[None, :]
        return ["".join(chr(c) for c in row if c != 0).rstrip() for row in codes]

    def decode(name: str, ds) -> np.ndarray:
        cls = matlab_class(ds)
        if cls == "char":
            notes.append(f"'{name}': char matrix (uint16 codes) decoded to text")
            return np.array(decode_chars(ds), dtype=str)
        if cls == "cell":
            refs = np.asarray(ds).T.ravel()
            out = []
            for r in refs:
                item = f[r]
                if matlab_class(item) not in ("char", "canonical empty") and \
                        not item.attrs.get("MATLAB_empty", 0):
                    raise DataError(f"'{name}': cell array holds {matlab_class(item)!r} "
                                    "values; only cell arrays of character vectors are "
                                    "supported")
                out.append("".join(decode_chars(item)))
            notes.append(f"'{name}': cell array of strings decoded to text")
            return np.array(out, dtype=str)
        if cls in ("string", "table", "timetable", "datetime", "categorical") or \
                "MATLAB_object_decode" in ds.attrs:
            raise DataError(f"'{name}' is a MATLAB {cls or 'object'}; save it as a "
                            "numeric vector, char matrix or cell array of character "
                            "vectors")
        if cls not in ("double", "single"):
            notes.append(f"'{name}': MATLAB class {cls} kept as stored")
        return _as_column(name, np.asarray(ds).T, notes)

    with h5py.File(path, "r") as f:
        for name in f.keys():
            if name.startswith("#"):
                continue
            obj = f[name]
            if isinstance(obj, h5py.Group):
                if matlab_class(obj) != "struct":
                    raise DataError(f"'{name}' is an HDF5 group of MATLAB class "
                                    f"{matlab_class(obj)!r}; not supported")
                fields = obj.attrs.get("MATLAB_fields")
                order = (["".join(c.decode() for c in fld) for fld in fields]
                         if fields is not None else list(obj.keys()))
                notes.append(f"'{name}': 1-by-1 struct; fields read as columns, in "
                             f"stored order: {', '.join(order)}")
                for field in order:
                    member = obj[field]
                    if isinstance(member, h5py.Group):
                        raise DataError(f"'{name}.{field}' is a nested struct; not supported")
                    if member.dtype == h5py.ref_dtype and matlab_class(member) != "cell":
                        raise DataError(f"'{name}' is a struct array; only a 1-by-1 "
                                        "struct of column vectors is supported")
                    _add(cols, field, decode(f"{name}.{field}", member))
            else:
                _add(cols, name, decode(name, obj))
    return cols, notes


def load_npz(path: str):
    notes = ["NPZ read with numpy.load (allow_pickle=False)"]
    cols = OrderedDict()
    with np.load(path, allow_pickle=False) as z:
        for name in z.files:
            cols[name] = _as_column(name, z[name], notes)
    return cols, notes


def load_table(path: str):
    """Return (columns, info). info has format, sha256, rows and notes."""
    lower = path.lower()
    if lower.endswith(".csv"):
        fmt, (cols, notes) = "csv", load_csv(path)
    elif lower.endswith(".npz"):
        fmt, (cols, notes) = "npz", load_npz(path)
    elif lower.endswith(".mat"):
        if _is_mat73(path):
            fmt, (cols, notes) = "mat-v7.3", load_mat_v73(path)
        else:
            fmt, (cols, notes) = "mat-v7", load_mat_v7(path)
    else:
        raise DataError(f"unsupported file type: {path} (use .csv, .mat or .npz)")
    lengths = {k: len(v) for k, v in cols.items()}
    if len(set(lengths.values())) > 1:
        raise DataError(f"columns have different lengths: {lengths}")
    info = {"path": path, "format": fmt, "sha256": sha256(path),
            "rows": next(iter(lengths.values()), 0), "columns": list(cols),
            "notes": notes}
    return cols, info


def describe(path: str) -> str:
    cols, info = load_table(path)
    lines = [f"file: {path}", f"format: {info['format']}", f"rows: {info['rows']}",
             f"sha256: {info['sha256']}", "columns:"]
    for name, v in cols.items():
        if v.dtype.kind in "fiu":
            finite = np.isfinite(v.astype(float))
            rng = (f"min {np.nanmin(v[finite]):.6g}, max {np.nanmax(v[finite]):.6g}"
                   if finite.any() else "no finite values")
            lines.append(f"  {name}: numeric ({v.dtype}), {rng}, "
                         f"non-finite {int((~finite).sum())}")
        else:
            uniq = sorted(set(v.tolist()))
            shown = ", ".join(repr(u) for u in uniq[:8]) + (" ..." if len(uniq) > 8 else "")
            lines.append(f"  {name}: text, {len(uniq)} distinct: {shown}")
    lines.append("loader notes:")
    lines += [f"  - {n}" for n in info["notes"]]
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        print("usage: load_data.py FILE", file=sys.stderr)
        sys.exit(2)
    try:
        print(describe(sys.argv[1]))
    except DataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)
