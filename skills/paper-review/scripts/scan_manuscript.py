#!/usr/bin/env python3
"""Deterministic checks on a LaTeX manuscript, for the paper-review Skill.

Read-only. Standard library only. Each finding has a rule, a review axis,
the file and line, and a quote of at most 25 words copied from that line, so
a reviewer can cite it and a person can check it.

    python3 scan_manuscript.py path/to/main.tex [--json scan.json] [--md scan.md]

Deterministic rules (pattern checks; the same input always gives the same
findings, and each says exactly what was searched for):

  claim-number-not-in-body  A4  a percentage, decimal or "N times"/"N-fold"
                                figure in the abstract or conclusions that
                                appears nowhere in the rest of the paper
  float-not-referenced      A6  a figure or table that is never referenced
                                (or has no \\label, so it cannot be)
  stochastic-without-seed   A3  random or Monte Carlo methods are described
                                but no random seed is mentioned anywhere
  no-availability-statement A3  no data or code availability statement found
                                anywhere (searched phrases listed in the
                                finding); location is the whole manuscript

Candidates (not problems by themselves; the reviewer judges them in context
and reports them, if at all, as `judgement`):

  strong-claim-wording      A4  "prove", "optimal", "always", "for all",
                                "guarantee", ... in the abstract or conclusions

Comments are ignored. `\\input` and `\\include` are followed if the files
exist; missing files are listed, because the checks above may then report
something that the missing file would have resolved.

A one-line summary goes to stderr in every case: how many deterministic
findings and candidates there are, and where the reports were written.

Exit codes: 0 = no deterministic findings; 1 = deterministic findings;
2 = usage or input error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

__version__ = "0.1.0"

AXES = {
    "A1": "Contribution",
    "A2": "Model and method",
    "A3": "Evidence and reproducibility",
    "A4": "Claim calibration",
    "A5": "Positioning",
    "A6": "Presentation",
}
CLAIM_NUMBER = re.compile(
    r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?:\\%|%|\s?percent\b|-fold\b|\s+times\b)"
    r"|(?<![\w.])(\d+\.\d+)(?![\w.])")
STOCHASTIC = re.compile(r"\b(Monte Carlo|stochastic|random(?:ly|ised|ized)?|bootstrap\w*)\b",
                        re.IGNORECASE)
SEED = re.compile(r"\bseeds?\b", re.IGNORECASE)
AVAILABILITY = re.compile(
    r"\b(?:data|code|software)(?: and (?:data|code|software))? availability\b|"
    r"\bavailable (?:at|from|on|in)\b|github\.com|gitlab\.com|zenodo|osf\.io|"
    r"\bdoi\.org/|\bsupplementary (?:code|data|material)",
    re.IGNORECASE)
AVAILABILITY_SEARCHED = ("searched the whole manuscript for: data/code/software availability, "
                         "available at/from/on/in, github.com, gitlab.com, zenodo, osf.io, "
                         "doi.org/, supplementary code/data/material")
STRONG = re.compile(
    r"\b(prove[sd]?|proof that|optimal(?:ly)?|always|never|guarantee[sd]?|for all|"
    r"universal(?:ly)?|definitive(?:ly)?|conclusively|in all cases|any (?:\w+ )?(?:system|"
    r"problem|epidemic|setting)s?)\b", re.IGNORECASE)
REF_CMDS = r"(?:ref|cref|Cref|autoref|eqref|vref|pageref|nameref)"


def strip_comment(line: str) -> str:
    out, i = line, 0
    while True:
        j = out.find("%", i)
        if j < 0:
            return out
        k, n = j - 1, 0
        while k >= 0 and out[k] == "\\":
            n += 1
            k -= 1
        if n % 2 == 0:
            return out[:j]
        i = j + 1


def quote(text: str, limit: int = 25) -> str:
    words = text.strip().split()
    return " ".join(words[:limit])


class Manuscript:
    """All lines of the manuscript in document order: (file, line, raw, clean)."""

    def __init__(self, main: str):
        self.main = os.path.abspath(main)
        self.root = os.path.dirname(self.main)
        self.lines, self.missing = [], []
        self._read(self.main, set())

    def rel(self, path):
        return os.path.relpath(path, self.root).replace(os.sep, "/")

    def _read(self, path, stack):
        if path in stack:
            return
        with open(path, encoding="utf-8", errors="replace") as fh:
            raw_lines = fh.read().split("\n")
        for n, raw in enumerate(raw_lines, 1):
            clean = strip_comment(raw.rstrip("\r"))
            m = re.search(r"\\(?:input|include)\s*\{([^}]+)\}", clean)
            if m:
                target = os.path.join(self.root, m.group(1).strip())
                found = next((c for c in (target, target + ".tex") if os.path.isfile(c)), None)
                if found:
                    self._read(found, stack | {path})
                else:
                    self.missing.append({"file": self.rel(path), "line": n,
                                         "target": m.group(1).strip()})
                continue
            self.lines.append((self.rel(path), n, raw.rstrip("\r"), clean))

    def regions(self):
        """Label each line 'front', 'abstract', 'body', 'conclusions' or 'back'."""
        out, state, in_doc = [], "front", False
        for f, n, raw, clean in self.lines:
            if "\\begin{document}" in clean:
                in_doc, state = True, "body"
            if in_doc and "\\begin{abstract}" in clean:
                state = "abstract"
            sec = re.search(r"\\section\*?\s*\{([^}]*)\}", clean)
            if sec and state != "back":
                state = "conclusions" if re.search(r"conclu", sec.group(1), re.I) else "body"
                if re.search(r"availability", sec.group(1), re.I):
                    state = "body"
            if re.search(r"\\begin\{thebibliography\}|\\bibliography\{|\\printbibliography|"
                         r"\\end\{document\}", clean):
                state = "back"
            out.append(state)
            if "\\end{abstract}" in clean:
                state = "body"
        return out


def finding(rule, kind, axis, f, n, evidence, message, scope=None):
    d = {"rule": rule, "kind": kind, "axis": axis, "file": f, "line": n,
         "evidence": evidence, "message": message}
    if scope:
        d["scope"] = scope
    return d


def scan(main: str) -> dict:
    ms = Manuscript(main)
    regions = ms.regions()
    out = []

    # claim-number-not-in-body
    body_text = "\n".join(c for (f, n, r, c), reg in zip(ms.lines, regions) if reg == "body")
    for (f, n, raw, clean), reg in zip(ms.lines, regions):
        if reg not in ("abstract", "conclusions"):
            continue
        for m in CLAIM_NUMBER.finditer(clean):
            num = m.group(1) or m.group(2)
            if not re.search(r"(?<![\w.])" + re.escape(num) + r"(?![\w]|\.\d)", body_text):
                where = "abstract" if reg == "abstract" else "conclusions"
                out.append(finding(
                    "claim-number-not-in-body", "deterministic", "A4", f, n, quote(raw),
                    f"'{m.group(0).strip()}' is stated in the {where} but the number {num} "
                    f"appears nowhere in the body of the paper; check it against the results"))

    # float-not-referenced
    all_clean = "\n".join(c for _, _, _, c in ms.lines)
    referenced = set()
    for m in re.finditer(r"\\" + REF_CMDS + r"\*?\s*\{([^}]+)\}", all_clean):
        referenced.update(k.strip() for k in m.group(1).split(","))
    float_env, float_start, float_label = None, None, None
    for f, n, raw, clean in ms.lines:
        b = re.search(r"\\begin\{(figure|table)\*?\}", clean)
        if b:
            float_env, float_start, float_label = b.group(1), (f, n, raw), None
        lab = re.search(r"\\label\{([^}]+)\}", clean)
        if float_env and lab:
            float_label = (lab.group(1).strip(), f, n, raw)
        if float_env and re.search(r"\\end\{(figure|table)\*?\}", clean):
            if float_label is None:
                sf, sn, sraw = float_start
                out.append(finding("float-not-referenced", "deterministic", "A6", sf, sn,
                                   quote(sraw), f"this {float_env} has no \\label, so the "
                                   f"text cannot refer to it"))
            elif float_label[0] not in referenced:
                key, lf, ln, lraw = float_label
                out.append(finding("float-not-referenced", "deterministic", "A6", lf, ln,
                                   quote(lraw), f"{float_env} '{key}' is never referenced "
                                   f"in the text"))
            float_env = None

    # stochastic-without-seed
    if not SEED.search(all_clean):
        for (f, n, raw, clean), reg in zip(ms.lines, regions):
            m = STOCHASTIC.search(clean)
            if m and reg in ("body", "abstract", "conclusions"):
                out.append(finding(
                    "stochastic-without-seed", "deterministic", "A3", f, n, quote(raw),
                    f"'{m.group(0)}' describes a random or Monte Carlo method, but no random "
                    f"seed is mentioned anywhere in the manuscript"))
                break

    # no-availability-statement
    if not AVAILABILITY.search(all_clean):
        out.append(finding("no-availability-statement", "deterministic", "A3",
                           ms.rel(ms.main), None, AVAILABILITY_SEARCHED,
                           "no data or code availability statement was found",
                           scope="manuscript"))

    # strong-claim-wording (candidates)
    for (f, n, raw, clean), reg in zip(ms.lines, regions):
        if reg in ("abstract", "conclusions"):
            for m in STRONG.finditer(clean):
                out.append(finding(
                    "strong-claim-wording", "candidate", "A4", f, n, quote(raw),
                    f"'{m.group(0)}' in the {reg}: check that the results support a claim "
                    f"this strong (candidate for judgement, not a problem by itself)"))

    order = {"deterministic": 0, "candidate": 1}
    out.sort(key=lambda d: (order[d["kind"]], d["line"] if d["line"] is not None else 10**9,
                            d["rule"]))
    return {"tool": f"scan_manuscript.py {__version__}", "manuscript": os.path.basename(main),
            "files_read": sorted({f for f, _, _, _ in ms.lines}, key=lambda x: (x != ms.rel(ms.main), x)),
            "lines_read": len(ms.lines), "missing_inputs": ms.missing, "findings": out}


def render_md(report: dict) -> str:
    det = [f for f in report["findings"] if f["kind"] == "deterministic"]
    cand = [f for f in report["findings"] if f["kind"] == "candidate"]
    lines = ["# Manuscript scan", "",
             f"- Manuscript: `{report['manuscript']}`; files read: "
             + ", ".join(f"`{f}`" for f in report["files_read"])
             + f" ({report['lines_read']} lines)",
             f"- {len(det)} deterministic finding(s), {len(cand)} candidate(s) for judgement",
             f"- Tool: {report['tool']} (read-only)", ""]
    if report["missing_inputs"]:
        lines += ["- Missing included files: " + ", ".join(
            f"`{m['target']}` ({m['file']}:{m['line']})" for m in report["missing_inputs"]), ""]
    for title, group in (("Deterministic findings", det),
                         ("Candidates for judgement (not problems by themselves)", cand)):
        lines += [f"## {title}", ""]
        if not group:
            lines += ["None.", ""]
            continue
        lines += ["| Location | Axis | Rule | Finding | Quote |", "|---|---|---|---|---|"]
        for f in group:
            loc = f"`{f['file']}:{f['line']}`" if f["line"] else f"`{f['file']}` (whole manuscript)"
            ev = f["evidence"].replace("|", "\\|")
            msg = f["message"].replace("|", "\\|")
            lines.append(f"| {loc} | {f['axis']} {AXES[f['axis']]} | {f['rule']} | {msg} | {ev} |")
        lines.append("")
    lines += ["## Limits", "",
              "- These are pattern checks. They do not judge whether the science is sound, "
              "and a clean scan does not mean the paper has no problems.",
              "- Only the LaTeX source is read; figures, data and code are not.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Deterministic manuscript checks (read-only).")
    p.add_argument("main")
    p.add_argument("--json")
    p.add_argument("--md")
    args = p.parse_args(argv)
    if not os.path.isfile(args.main):
        print(f"error: {args.main} not found", file=sys.stderr)
        return 2
    report = scan(args.main)
    root = os.path.dirname(os.path.abspath(args.main)) + os.sep
    for path in (args.json, args.md):
        if path and os.path.abspath(path).startswith(root):
            print("error: refusing to write into the manuscript folder", file=sys.stderr)
            return 2
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
            fh.write("\n")
    md = render_md(report)
    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(md)
    else:
        sys.stdout.write(md)
    print(summary_line(report, args.md, args.json), file=sys.stderr)
    return 1 if any(f["kind"] == "deterministic" for f in report["findings"]) else 0


def summary_line(report: dict, md_path, json_path) -> str:
    det = sum(1 for f in report["findings"] if f["kind"] == "deterministic")
    cand = len(report["findings"]) - det
    where = "; ".join(x for x in (f"Markdown: {md_path}" if md_path else "Markdown: standard output",
                                  f"JSON: {json_path}" if json_path else "") if x)
    line = (f"Scan complete: {det} deterministic finding(s), {cand} candidate(s) for the "
            f"reviewer to judge. {where}.")
    if det:
        line += " Exit code 1 = deterministic findings to report or dismiss (not an error)."
    return line


if __name__ == "__main__":
    sys.exit(main())
