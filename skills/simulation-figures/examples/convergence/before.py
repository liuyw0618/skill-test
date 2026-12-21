#!/usr/bin/env python3
"""Build the "before" sample: what default plotting and table code produces
from the same source data, without this Skill.

It uses Matplotlib's default figure size and styles (only the font family is
pinned, so that the output is the same on every machine), plots the raw
columns on linear axes, and dumps the data rows into a LaTeX table with
\\hline rules and full-precision floats, as a quick script typically would.
Nothing here is edited by hand; the point is to measure the defaults.

    python3 before.py            # writes before/figure.pdf, table.tex, audit.md
"""

from __future__ import annotations

import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))

import audit_pdf  # noqa: E402

COLUMN_WIDTH_MM = 88.9  # same target column as the "after" figure


def main():
    out = os.path.join(HERE, "before")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(HERE, "data", "source.csv"), newline="") as fh:
        rows = list(csv.DictReader(fh))

    import matplotlib
    matplotlib.use("pdf")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "DejaVu Sans"

    fig, ax = plt.subplots()
    for m in ("euler", "heun", "rk4"):
        sel = [r for r in rows if r["method"] == m]
        h = [float(r["h"]) for r in sel]
        e = [float(r["error"]) if r["error"] else float("nan") for r in sel]
        ax.plot(h, e, label=m)  # NaN points are dropped by Matplotlib without notice
    ax.set_xlabel("h")
    ax.set_ylabel("error")
    ax.legend()
    fig.savefig(os.path.join(out, "figure.pdf"), metadata={"CreationDate": None})
    plt.close(fig)

    lines = ["\\begin{tabular}{|l|l|l|l|l|}", "\\hline",
             "method & n\\_steps & h & error & status \\\\", "\\hline"]
    for r in rows:
        err = repr(float(r["error"])) if r["error"] else "nan"
        lines.append(f"{r['method']} & {r['n_steps']} & {r['h']} & {err} & {r['status']} \\\\")
    lines += ["\\hline", "\\end{tabular}", ""]
    with open(os.path.join(out, "table.tex"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    a = audit_pdf.audit(os.path.join(out, "figure.pdf"))
    scale = COLUMN_WIDTH_MM / a["width_mm"]
    nan_rows = [r for r in rows if not r["error"]]
    report = [
        "# Audit of the \"before\" sample (default output, same source data)", "",
        "Measured with `scripts/audit_pdf.py`; nothing in this sample was edited by hand.", "",
        f"- Figure width: {a['width_mm']} mm, height {a['height_mm']} mm (Matplotlib default "
        f"6.4 x 4.8 in).",
        f"- Text size in the file: {a['min_font_pt']} to {a['max_font_pt']} pt.",
        f"- Placed in a {COLUMN_WIDTH_MM} mm column, the figure is scaled by {scale:.3f}, so "
        f"the smallest text prints at {a['min_font_pt'] * scale:.2f} pt.",
        "- Axes are linear: errors from 1e-8 to 1e1 collapse onto the x-axis except Euler's "
        "largest step, so the convergence orders cannot be read.",
        "- Axis labels have no description (\"h\", \"error\"); legend shows internal codes.",
        f"- {len(nan_rows)} runs with no error value (diverged) were dropped by the plotting "
        "library without any message, note or caption text.",
        "- Lines differ by colour only (default colour cycle), with no markers.",
        f"- The table dumps all {len(rows)} raw rows with up to 17 significant digits, "
        "vertical rules and \\hline instead of booktabs rules; it reports no derived "
        "quantity (such as the observed order) and gives no rounding rule.",
        "- Fonts: " + "; ".join(f"{f['name']} ({f['subtype']})" for f in a["fonts"]) + ".",
        "",
    ]
    with open(os.path.join(out, "audit.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(report))
    print("\n".join(report))


if __name__ == "__main__":
    main()
