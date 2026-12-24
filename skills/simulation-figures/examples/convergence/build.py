#!/usr/bin/env python3
"""Build the journal-ready figure, booktabs table, caption and audit log
for the convergence example ("after" sample).

Everything is produced from one source file by this script:

    python3 build.py                              # default: data/source.csv
    python3 build.py --source data/source_v73.mat --out /tmp/out

Outputs (in --out, default ./after):
    figure.pdf          vector figure, fixed width, fonts embedded
    table.tex           booktabs table (numbers generated, never typed)
    table_values.json   full-precision value and format rule of every cell
    caption.tex         figure and table captions, including the exclusion note
    audit.json          machine-readable audit log
    audit.md            the same audit log for people

The figure specification below (SPEC) is what the user agreed to in the
Skill's step 1. The exclusion rule is the user's own wording.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))

import audit_pdf  # noqa: E402
import exclusions  # noqa: E402
import load_data  # noqa: E402
import table_tools as tt  # noqa: E402

SPEC = {
    "purpose": "Show the convergence of three explicit methods on the logistic ODE "
               "and report each method's observed order of accuracy.",
    "x": {"column": "h", "label": "Step size $h$", "scale": "log"},
    "y": {"column": "error", "label": "Maximum absolute error", "scale": "log"},
    "group": {"column": "method", "order": ["euler", "heun", "rk4"],
              "names": {"euler": "Forward Euler", "heun": "Heun (RK2)", "rk4": "RK4"}},
    "exclusion_rule": {
        "column": "status", "op": "==", "value": "diverged", "stated_by": "user",
        "wording": "Exclude runs whose solver diverged (status = diverged)",
    },
    "order_fit": {"min_n_steps": 32,
                  "wording": "Observed order p = least-squares slope of log10(error) "
                             "against log10(h), using the runs with N >= 32",
                  "latex": "The observed order $p$ is the least-squares slope of "
                           "$\\log_{10}$(error) against $\\log_{10} h$ over the runs "
                           "with $N\\geq 32$"},
    "figure": {"width_mm": 88.9, "height_mm": 66.0, "min_font_pt": 7.0,
               "font_family": "DejaVu Sans", "fonttype": 42},
    # Okabe-Ito colour-blind-safe palette; methods also differ by marker and line style.
    "palette": {"name": "Okabe-Ito", "colors": ["#0072B2", "#D55E00", "#009E73"],
                "markers": ["o", "s", "^"], "linestyles": ["-", "--", "-."]},
    "table": {"finest_n_steps": 512,
              "rules": {"runs_used": "int", "runs_excluded": "int", "order": "fixed:2",
                        "error_finest": "sci:3"}},
}


# --------------------------------------------------------------------------
# Computations (the only place table numbers come from)
# --------------------------------------------------------------------------

def observed_order(h: np.ndarray, err: np.ndarray) -> float:
    """Least-squares slope of log10(err) against log10(h)."""
    x, y = np.log10(h), np.log10(err)
    xm, ym = x.mean(), y.mean()
    return float(((x - xm) * (y - ym)).sum() / ((x - xm) ** 2).sum())


def table_values(cols: dict, keep: np.ndarray) -> dict:
    out = {}
    method, n = cols["method"], cols["n_steps"]
    for m in SPEC["group"]["order"]:
        sel = method == m
        used = sel & keep
        fit = used & (n >= SPEC["order_fit"]["min_n_steps"])
        finest = used & (n == SPEC["table"]["finest_n_steps"])
        if finest.sum() != 1:
            raise ValueError(f"expected exactly one {m} run with N = "
                             f"{SPEC['table']['finest_n_steps']}, found {int(finest.sum())}")
        out[f"{m}/runs_used"] = float(used.sum())
        out[f"{m}/runs_excluded"] = float((sel & ~keep).sum())
        out[f"{m}/order"] = observed_order(cols["h"][fit], cols["error"][fit])
        out[f"{m}/error_finest"] = float(cols["error"][finest][0])
    return out


# --------------------------------------------------------------------------
# Figure
# --------------------------------------------------------------------------

def make_figure(cols, keep, path):
    import matplotlib
    matplotlib.use("pdf")
    import matplotlib.pyplot as plt

    fs = SPEC["figure"]
    plt.rcParams.update({
        "font.family": fs["font_family"], "mathtext.fontset": "dejavusans",
        "pdf.fonttype": fs["fonttype"], "font.size": 10,
        "axes.labelsize": 10, "legend.fontsize": 9,
        # Log-axis exponents are drawn at 70 % of the tick-label size;
        # 10 pt tick labels keep the exponents at 7 pt.
        "xtick.labelsize": 10, "ytick.labelsize": 10,
        "axes.linewidth": 0.6, "lines.linewidth": 1.0, "lines.markersize": 4,
    })
    fig, ax = plt.subplots(figsize=(fs["width_mm"] / 25.4, fs["height_mm"] / 25.4),
                           layout="constrained")
    pal = SPEC["palette"]
    for i, m in enumerate(SPEC["group"]["order"]):
        sel = (cols["method"] == m) & keep
        order = np.argsort(cols["h"][sel])
        ax.plot(cols["h"][sel][order], cols["error"][sel][order], color=pal["colors"][i],
                marker=pal["markers"][i], linestyle=pal["linestyles"][i],
                label=SPEC["group"]["names"][m])
    ax.set_xscale("log")
    ax.set_yscale("log")
    h_used = cols["h"][keep]
    e_used = cols["error"][keep]
    xlim = (10 ** np.floor(np.log10(h_used.min())), 10 ** np.ceil(np.log10(h_used.max())))
    ylim = (10 ** np.floor(np.log10(e_used.min())), 10 ** np.ceil(np.log10(e_used.max())))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xlabel(SPEC["x"]["label"])
    ax.set_ylabel(SPEC["y"]["label"])
    ax.legend(frameon=False, loc="lower right")
    fig.savefig(path, metadata={"CreationDate": None})
    plt.close(fig)
    return {"x": {"scale": "log", "limits": list(map(float, xlim)),
                  "rule": "outward to whole decades around the plotted data"},
            "y": {"scale": "log", "limits": list(map(float, ylim)),
                  "rule": "outward to whole decades around the plotted data"},
            "points_plotted": int(keep.sum()), "points_not_plotted": int((~keep).sum())}


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------

def describe_record(r):
    name = exclusions.latex_escape(SPEC["group"]["names"][r["method"]])
    return f"{name} with $N={int(r['n_steps'])}$"


def build(source: str, out: str) -> dict:
    os.makedirs(out, exist_ok=True)
    cols, info = load_data.load_table(source)
    for c in ("method", "n_steps", "h", "error", "status"):
        if c not in cols:
            raise load_data.DataError(f"source is missing column '{c}'")
    keep, excl_log = exclusions.apply_rule(cols, SPEC["exclusion_rule"], ["method", "n_steps"])
    nonfinite_kept = int((~np.isfinite(cols["error"][keep])).sum())
    if nonfinite_kept:
        raise load_data.DataError(f"{nonfinite_kept} kept rows have non-finite error; "
                                  "state a rule for them instead of letting the plot "
                                  "drop them silently")

    # Figure
    fig_path = os.path.join(out, "figure.pdf")
    axes = make_figure(cols, keep, fig_path)
    measured = audit_pdf.audit(fig_path)
    measured["file"] = "figure.pdf"

    # Table
    values = table_values(cols, keep)
    rules = SPEC["table"]["rules"]
    rows = []
    for m in SPEC["group"]["order"]:
        rows.append([tt.Cell.label(f"{m}/name", SPEC["group"]["names"][m])] +
                    [tt.Cell.number(f"{m}/{k}", values[f"{m}/{k}"], rules[k])
                     for k in ("runs_used", "runs_excluded", "order", "error_finest")])
    header = ["Method", "Used", "Excl.", "Order $p$",
              f"Max.\\ error, $N={SPEC['table']['finest_n_steps']}$"]
    tex_path = os.path.join(out, "table.tex")
    values_path = os.path.join(out, "table_values.json")
    tt.write_booktabs(header, rows, "lrrrr", tex_path, values_path,
                      note=f"Source: {os.path.basename(source)} (sha256 {info['sha256'][:16]}...)")
    table_failures = tt.check(tex_path, values_path)

    # Captions
    note = exclusions.caption_note(excl_log, describe_record)
    synthetic = ("Synthetic data: errors of three explicit methods solving the logistic "
                 "equation $y'=ry(1-y/K)$ with $r=12$, $K=1$, $y(0)=0.01$ on $[0,2]$.")
    fig_caption = (f"{synthetic} Maximum absolute error against the exact solution for "
                   f"$N=4,\\dots,512$ steps. {note}")
    tab_caption = (f"Observed order of accuracy and error at the finest step. Used and "
                   f"Excl.: number of runs kept and excluded per method. "
                   f"{SPEC['order_fit']['latex']}. {note}")
    with open(os.path.join(out, "caption.tex"), "w", encoding="utf-8") as fh:
        fh.write("% Generated by build.py\n")
        fh.write(f"\\newcommand{{\\FigCaption}}{{{fig_caption}}}\n")
        fh.write(f"\\newcommand{{\\TabCaption}}{{{tab_caption}}}\n")

    fs = SPEC["figure"]
    audit = {
        "source": {**{k: info[k] for k in ("format", "sha256", "rows", "columns")},
                   "file": os.path.basename(source), "loader_notes": info["notes"],
                   "provenance": "synthetic; generated by generate_source_data.py"},
        "data_handling": [
            "Loaded all rows; no rows were added, interpolated, smoothed or resampled.",
            f"Exclusion rule applied ({excl_log['n_excluded']} excluded, "
            f"{excl_log['n_kept']} kept).",
            "Plotted values are the source values unchanged; the axes are logarithmic.",
            SPEC["order_fit"]["wording"] + ".",
        ],
        "exclusions": excl_log,
        "caption_note": note,
        "rounding": {k: tt.describe_rule(v) for k, v in rules.items()},
        "axes": axes,
        "figure": {
            "requested_width_mm": fs["width_mm"], "requested_height_mm": fs["height_mm"],
            "measured_width_mm": measured["width_mm"],
            "measured_height_mm": measured["height_mm"],
            "width_ok": abs(measured["width_mm"] - fs["width_mm"]) <= 0.5,
            "required_min_font_pt": fs["min_font_pt"],
            "measured_min_font_pt": measured["min_font_pt"],
            "measured_max_font_pt": measured["max_font_pt"],
            "min_font_ok": measured["min_font_pt"] >= fs["min_font_pt"] - 1e-6,
            "smallest_text": measured["smallest_text"],
            "fonts": measured["fonts"],
            "palette": SPEC["palette"],
        },
        "table": {"cells": len(rows) * 5, "self_check_failures": table_failures,
                  "values": values},
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "matplotlib": __import__("matplotlib").__version__},
    }
    with open(os.path.join(out, "audit.json"), "w", encoding="utf-8") as fh:
        json.dump(audit, fh, indent=2)
        fh.write("\n")
    with open(os.path.join(out, "audit.md"), "w", encoding="utf-8") as fh:
        fh.write(render_audit_md(audit))
    return audit


def _fmt_axis(a):
    lo, hi = a["limits"]
    return f"{a['scale']}, {lo:g} to {hi:g} ({a['rule']})"


def render_audit_md(a: dict) -> str:
    f = a["figure"]
    yes = lambda ok: "PASS" if ok else "FAIL"  # noqa: E731
    lines = [
        "# Audit log: convergence example", "",
        "## Source", "",
        f"- File: `{a['source']['file']}` ({a['source']['format']}), "
        f"{a['source']['rows']} rows, columns {', '.join(a['source']['columns'])}",
        f"- SHA-256: `{a['source']['sha256']}`",
        f"- Provenance: {a['source']['provenance']}",
    ] + [f"- Loader: {n}" for n in a["source"]["loader_notes"]] + [
        "", "## Data handling", "",
    ] + [f"- {s}" for s in a["data_handling"]] + [
        "", "## Excluded points", "",
    ]
    ex = a["exclusions"]
    if ex["n_excluded"]:
        r = ex["rule"]
        lines.append(f"- Rule (stated by the {r['stated_by']}): \"{r['wording']}\" "
                     f"(`{r['column']} {r['op']} {r['value']}`)")
        lines += [f"- Excluded: {e['method']}, N = {int(e['n_steps'])} "
                  f"({r['column']} = {e[r['column']]})" for e in ex["excluded"]]
        lines.append(f"- Caption note: {a['caption_note']}")
    else:
        lines.append("- None.")
    lines += ["", "## Rounding (table)", ""] + \
        [f"- {k}: {v}" for k, v in a["rounding"].items()] + [
        "", "## Axes", "",
        f"- x: {_fmt_axis(a['axes']['x'])}",
        f"- y: {_fmt_axis(a['axes']['y'])}",
        f"- Points plotted: {a['axes']['points_plotted']}; not plotted: "
        f"{a['axes']['points_not_plotted']} (the excluded runs)",
        "", "## Figure measurements (read from the PDF)", "",
        f"- Width: {f['measured_width_mm']} mm (requested {f['requested_width_mm']} mm): "
        f"{yes(f['width_ok'])}",
        f"- Height: {f['measured_height_mm']} mm",
        f"- Smallest text: {f['measured_min_font_pt']} pt (required >= "
        f"{f['required_min_font_pt']} pt): {yes(f['min_font_ok'])}; "
        f"largest text: {f['measured_max_font_pt']} pt",
        "- Smallest text runs: " + ", ".join(f"'{t['text']}' {t['size_pt']} pt"
                                             for t in f["smallest_text"][:3]),
        "- Fonts: " + "; ".join(f"{x['name']} ({x['subtype']}, "
                                f"{'embedded' if x['embedded'] else 'NOT embedded'})"
                                for x in f["fonts"]),
        f"- Palette: {f['palette']['name']} {', '.join(f['palette']['colors'])}; "
        f"markers {' '.join(f['palette']['markers'])}; distinct line styles",
        "", "## Table", "",
        f"- Cells: {a['table']['cells']}; self-check: "
        + ("PASS" if not a["table"]["self_check_failures"]
           else "FAIL: " + "; ".join(a["table"]["self_check_failures"])),
        "- Independent recomputation: run `python3 recompute.py` and "
        "`table_tools.py check ... --recomputed` (see README).",
        "", "## Environment", "",
        f"- Python {a['environment']['python']}, NumPy {a['environment']['numpy']}, "
        f"Matplotlib {a['environment']['matplotlib']}", "",
    ]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--source", default=os.path.join(HERE, "data", "source.csv"))
    p.add_argument("--out", default=os.path.join(HERE, "after"))
    args = p.parse_args(argv)
    try:
        audit = build(args.source, args.out)
    except load_data.DataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    f = audit["figure"]
    ok = f["width_ok"] and f["min_font_ok"] and not audit["table"]["self_check_failures"]
    print(f"figure: {f['measured_width_mm']} mm wide, smallest text "
          f"{f['measured_min_font_pt']} pt; table self-check "
          f"{'PASS' if not audit['table']['self_check_failures'] else 'FAIL'}; "
          f"excluded {audit['exclusions']['n_excluded']} run(s); "
          f"outputs written to {args.out}" + ("" if ok else " (CHECKS FAILED, exit 1)"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
