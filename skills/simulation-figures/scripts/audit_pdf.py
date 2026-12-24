#!/usr/bin/env python3
"""Measure a figure PDF: page size, smallest and largest text size, fonts.

The numbers come from the PDF file itself, not from the plotting script's
settings, so they reflect what a journal's production system will see.

- Page width and height: from the first page's MediaBox, in millimetres.
- Text sizes: every text-showing operation is visited; the effective size
  is the font size multiplied by the vertical scale of the combined text and
  transformation matrices, in points. Superscripts and subscripts (for
  example the exponents in log-axis tick labels) count as text.
- Fonts: name, subtype and whether the font program is embedded. Type 3
  fonts carry their glyphs inside the PDF and are reported as embedded, but
  some publishers ask for Type 1 or TrueType instead.

Usage:
    python3 audit_pdf.py figure.pdf [--min-font 7] [--width-mm 88.9]

Exit code 0 if every requested threshold is met, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

PT_PER_MM = 72 / 25.4


def _mat_mul(a, b):
    """Multiply two PDF affine matrices [a b c d e f]."""
    return [
        a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3],
        a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
        a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5],
    ]


def _fonts(page) -> list[dict]:
    out = []
    res = page.get("/Resources") or {}
    fonts = res.get("/Font") or {}
    for key in fonts:
        fd = fonts[key].get_object()
        subtype = str(fd.get("/Subtype", ""))
        name = str(fd.get("/BaseFont", fd.get("/Name", key)))
        embedded = subtype == "/Type3"
        desc = fd.get("/FontDescriptor")
        if desc is None and "/DescendantFonts" in fd:
            desc = fd["/DescendantFonts"][0].get_object().get("/FontDescriptor")
        if desc is not None:
            desc = desc.get_object()
            embedded = embedded or any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3"))
        out.append({"name": name.lstrip("/"), "subtype": subtype.lstrip("/"),
                    "embedded": bool(embedded)})
    return sorted(out, key=lambda f: f["name"])


def audit(path: str) -> dict:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise SystemExit("audit_pdf.py needs pypdf (pip install pypdf)") from exc
    reader = PdfReader(path)
    page = reader.pages[0]
    box = page.mediabox
    width_pt, height_pt = float(box.width), float(box.height)
    runs = []

    def visit(text, cm, tm, font_dict, font_size):
        if not text or not text.strip():
            return
        m = _mat_mul(tm, cm)
        scale = math.hypot(m[2], m[3])
        runs.append({"text": text.strip(), "size_pt": round(float(font_size) * scale, 3)})

    page.extract_text(visitor_text=visit)
    sizes = [r["size_pt"] for r in runs]
    return {
        "file": path,
        "pages": len(reader.pages),
        "width_mm": round(width_pt / PT_PER_MM, 2),
        "height_mm": round(height_pt / PT_PER_MM, 2),
        "text_runs": len(runs),
        "min_font_pt": min(sizes) if sizes else None,
        "max_font_pt": max(sizes) if sizes else None,
        "smallest_text": sorted(runs, key=lambda r: r["size_pt"])[:5],
        "fonts": _fonts(page),
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Measure a figure PDF.")
    p.add_argument("pdf")
    p.add_argument("--min-font", type=float, help="required smallest text size in pt")
    p.add_argument("--width-mm", type=float, help="required page width in mm")
    p.add_argument("--width-tol-mm", type=float, default=0.5)
    args = p.parse_args(argv)
    if not os.path.isfile(args.pdf):
        print(f"PDF AUDIT NOT RUN: {args.pdf} does not exist. Did the build step finish "
              "and write to this folder?", file=sys.stderr)
        return 2
    result = audit(args.pdf)
    ok = True
    if args.min_font is not None:
        result["min_font_ok"] = result["min_font_pt"] is not None and \
            result["min_font_pt"] >= args.min_font - 1e-6
        ok &= result["min_font_ok"]
    if args.width_mm is not None:
        result["width_ok"] = abs(result["width_mm"] - args.width_mm) <= args.width_tol_mm
        ok &= result["width_ok"]
    print(json.dumps(result, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
