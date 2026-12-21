#!/usr/bin/env python3
"""Generate the SYNTHETIC source data for the convergence example.

This is a real computation, not real-world or unpublished data: it solves the
logistic ordinary differential equation

    y'(t) = r y (1 - y / K),   y(0) = y0,   0 <= t <= T,

with three explicit one-step methods (forward Euler, Heun, classical
Runge-Kutta of order 4) for several numbers of steps N, and records the
maximum absolute error against the exact solution

    y(t) = K / (1 + (K / y0 - 1) exp(-r t)).

A run is marked "diverged" if the numerical solution becomes non-finite or
exceeds 1e6 in magnitude; its error is then recorded as NaN.

The same table is written in four formats, so that the Skill's loaders can be
tested on identical content:

    data/source.csv          comma-separated values
    data/source_v7.mat       MATLAB v7 (compressed v5 format, via SciPy)
    data/source_v73.mat      MATLAB v7.3 (HDF5 layout, via h5py)
    data/source.npz          NumPy archive

The .mat files are written by Python in MATLAB's documented layouts; they
were not produced by MATLAB itself.

Run from this folder:  python3 generate_source_data.py
"""

from __future__ import annotations

import csv
import os

import numpy as np

R, K, Y0, T = 12.0, 1.0, 0.01, 2.0
METHODS = ["euler", "heun", "rk4"]
STEPS = [4, 8, 16, 32, 64, 128, 256, 512]
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")


def rhs(y):
    return R * y * (1.0 - y / K)


def exact(t):
    return K / (1.0 + (K / Y0 - 1.0) * np.exp(-R * t))


def step(method, y, h):
    if method == "euler":
        return y + h * rhs(y)
    if method == "heun":
        k1 = rhs(y)
        k2 = rhs(y + h * k1)
        return y + 0.5 * h * (k1 + k2)
    k1 = rhs(y)
    k2 = rhs(y + 0.5 * h * k1)
    k3 = rhs(y + 0.5 * h * k2)
    k4 = rhs(y + h * k3)
    return y + h / 6.0 * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def run(method, n):
    h = T / n
    y, err = Y0, 0.0
    with np.errstate(all="ignore"):
        for i in range(1, n + 1):
            y = step(method, y, h)
            if not np.isfinite(y) or abs(y) > 1e6:
                return h, float("nan"), "diverged"
            err = max(err, abs(y - exact(i * h)))
    return h, err, "ok"


def build():
    rows = []
    for m in METHODS:
        for n in STEPS:
            h, err, status = run(m, n)
            rows.append((m, n, h, err, status))
    return rows


def write_all(rows):
    os.makedirs(DATA, exist_ok=True)
    method = np.array([r[0] for r in rows])
    n_steps = np.array([r[1] for r in rows], dtype=float)
    h = np.array([r[2] for r in rows])
    error = np.array([r[3] for r in rows])
    status = np.array([r[4] for r in rows])

    with open(os.path.join(DATA, "source.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["method", "n_steps", "h", "error", "status"])
        for r in rows:
            w.writerow([r[0], r[1], repr(float(r[2])), "" if np.isnan(r[3]) else repr(float(r[3])), r[4]])

    np.savez(os.path.join(DATA, "source.npz"), method=method, n_steps=n_steps,
             h=h, error=error, status=status)

    from scipy.io import savemat
    savemat(os.path.join(DATA, "source_v7.mat"),
            {"method": method.astype("U"), "n_steps": n_steps[:, None], "h": h[:, None],
             "error": error[:, None], "status": status.astype("U")},
            do_compression=True, oned_as="column")

    write_mat73(os.path.join(DATA, "source_v73.mat"), method, n_steps, h, error, status)


def write_mat73(path, method, n_steps, h, error, status):
    """Write variables in MATLAB's v7.3 HDF5 layout (512-byte user block,
    column-major arrays, char matrices as uint16 with MATLAB_class='char')."""
    import h5py

    def char_matrix(strings):
        width = max(len(s) for s in strings)
        codes = np.array([[ord(c) for c in s.ljust(width)] for s in strings], dtype=np.uint16)
        return codes.T  # MATLAB m-by-width char matrix is stored as width-by-m

    with h5py.File(path, "w", userblock_size=512) as f:
        for name, vec in (("n_steps", n_steps), ("h", h), ("error", error)):
            ds = f.create_dataset(name, data=vec[None, :])  # m-by-1 stored as 1-by-m
            ds.attrs["MATLAB_class"] = np.bytes_("double")
        for name, strings in (("method", method), ("status", status)):
            ds = f.create_dataset(name, data=char_matrix(list(strings)))
            ds.attrs["MATLAB_class"] = np.bytes_("char")
            ds.attrs["MATLAB_int_decode"] = np.int32(2)
    header = b"MATLAB 7.3 MAT-file, Platform: GLNXA64, Created on: n/a HDF5 schema 1.00 ."
    with open(path, "r+b") as fh:
        fh.write(header.ljust(116, b" ") + b"\x00" * 8 + b"\x00\x02" + b"IM")


if __name__ == "__main__":
    rows = build()
    write_all(rows)
    for r in rows:
        print(f"{r[0]:6s} N={r[1]:4d} h={r[2]:.6f} error={r[3]:.3e} {r[4]}")
