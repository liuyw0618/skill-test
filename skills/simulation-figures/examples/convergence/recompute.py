#!/usr/bin/env python3
"""Independently recompute every number in the convergence table.

Deliberately shares no code with build.py or scripts/load_data.py: it reads
each file format with the plain library call, applies the stated exclusion
rule and fit range itself, and fits the order with numpy.polyfit instead of
the closed-form slope used in build.py. If both paths agree, a table number
cannot have come from a typo or a bug in only one of them.

    python3 recompute.py data/source.csv --out recomputed.json
    python3 ../../scripts/table_tools.py check after/table.tex \
        after/table_values.json --recomputed recomputed.json

Without --out the JSON goes to stdout. Prefer --out: in Windows PowerShell
5, `> file` writes UTF-16, which other tools may not read.
"""

from __future__ import annotations

import csv
import json
import sys

import numpy as np

METHODS = ["euler", "heun", "rk4"]
MIN_N_FOR_FIT = 32          # stated fit range: N >= 32
FINEST_N = 512
EXCLUDE_STATUS = "diverged"  # stated rule: exclude runs whose solver diverged


def read(path: str) -> dict:
    p = path.lower()
    if p.endswith(".csv"):
        with open(path, newline="") as fh:
            rows = list(csv.DictReader(fh))
        return {
            "method": [r["method"] for r in rows],
            "n_steps": [int(r["n_steps"]) for r in rows],
            "h": [float(r["h"]) for r in rows],
            "error": [float(r["error"]) if r["error"] else float("nan") for r in rows],
            "status": [r["status"] for r in rows],
        }
    if p.endswith(".npz"):
        z = np.load(path)
        return {k: z[k].tolist() for k in ("method", "n_steps", "h", "error", "status")}
    with open(path, "rb") as fh:
        is_hdf5 = fh.read(19) == b"MATLAB 7.3 MAT-file"
    if is_hdf5:
        import h5py
        with h5py.File(path, "r") as f:
            # MATLAB itself saves `save(f, 'data', '-v7.3')` with a 1-by-1
            # struct as an HDF5 group whose text fields are cell arrays.
            g = f["data"] if "data" in f else f

            def text(name):
                ds = g[name]
                if ds.dtype == h5py.ref_dtype:   # cell array of char vectors
                    return ["".join(map(chr, f[r][()].ravel())).strip()
                            for r in ds[()].T.ravel()]
                return ["".join(map(chr, col)).strip() for col in ds[()].T]
            return {"method": text("method"), "status": text("status"),
                    **{k: g[k][()].ravel().tolist() for k in ("n_steps", "h", "error")}}
    from scipy.io import loadmat
    m = loadmat(path, squeeze_me=True, struct_as_record=False)
    src = m["data"] if "data" in m else m
    get = (lambda k: getattr(src, k)) if "data" in m else (lambda k: src[k])
    return {"method": [str(s).strip() for s in get("method")],
            "status": [str(s).strip() for s in get("status")],
            **{k: np.asarray(get(k), dtype=float).ravel().tolist()
               for k in ("n_steps", "h", "error")}}


def recompute(path: str) -> dict:
    d = read(path)
    rows = list(zip(d["method"], d["n_steps"], d["h"], d["error"], d["status"]))
    out = {}
    for m in METHODS:
        mine = [r for r in rows if r[0] == m]
        used = [r for r in mine if r[4] != EXCLUDE_STATUS]
        fit = [r for r in used if r[1] >= MIN_N_FOR_FIT]
        slope = np.polyfit(np.log10([r[2] for r in fit]), np.log10([r[3] for r in fit]), 1)[0]
        [finest] = [r for r in used if int(r[1]) == FINEST_N]
        out[f"{m}/runs_used"] = len(used)
        out[f"{m}/runs_excluded"] = len(mine) - len(used)
        out[f"{m}/order"] = float(slope)
        out[f"{m}/error_finest"] = float(finest[3])
    return out


def main(argv=None) -> int:
    import argparse
    p = argparse.ArgumentParser(description="Independently recompute the table values.")
    p.add_argument("source")
    p.add_argument("--out", help="write the JSON to this file (UTF-8) instead of stdout")
    args = p.parse_args(argv)
    values = recompute(args.source)
    if args.out:
        import os
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(values, fh, indent=2)
            fh.write("\n")
        print(f"recomputed {len(values)} values from {args.source}; written to {args.out}",
              file=sys.stderr)
    else:
        json.dump(values, sys.stdout, indent=2)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
