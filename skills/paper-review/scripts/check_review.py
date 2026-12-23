#!/usr/bin/env python3
"""Validate a six-axis review (JSON) against the manuscript and render it.

Read-only for the manuscript. Standard library only.

    python3 check_review.py review.json path/to/main.tex [--md review.md]

The review is accepted only if every rule below holds. Failures are printed
one per line, and no Markdown is written while any failure remains.

  R1  all six axes A1..A6 have a status: "findings listed", "no issues
      found" or "could not assess" (with a reason); "findings listed" if and
      only if the axis has at least one finding
  R2  every finding has id, axis, kind (deterministic | judgement), severity
      (major | minor), location, problem and request; ids are unique
  R3  every location names a file and line(s) that exist in the manuscript
  R4  every quoted evidence span (finding and related locations) has at most
      25 words and appears verbatim, whitespace-normalised, on the cited
      line(s)
  R5  a "deterministic" finding names a rule and matches a finding of
      scan_manuscript.py at the same file and line (or scope); judgement
      cannot be passed off as a script result
  R6  every deterministic finding of the scanner is either reported or listed
      under "dismissed" with a reason; nothing is dropped silently
  R7  reviewer-written text (problem, request, axis reasons, coverage, summary)
      contains no acceptance or rejection outcome, recommendation, score or
      rating
  R8  reviewer-written text adds no references: no DOI, URL or author-year
      citation, and no \\cite key that the manuscript does not itself cite
  R9  no rewriting: problem and request have at most 60 words each, and no
      field carries replacement text (rewrite, replacement, suggested_text,
      revised_text)
  R10 at most ten prioritised revisions, each naming an existing finding
  R11 the review states the reviewer's standing (author, or permission) and
      what was read (coverage)

The full review.json schema, including the whole-manuscript location, is
in SKILL.md ("review.json schema"). The last line printed is always a
one-line summary: valid or not, how many findings or problems, and where the
Markdown was written.

Exit codes: 0 = valid; 1 = invalid; 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan_manuscript as sm  # noqa: E402

STATUSES = {"findings listed", "no issues found", "could not assess"}
KINDS = {"deterministic", "judgement"}
SEVERITIES = {"major", "minor"}
DETERMINISTIC_RULES = {"claim-number-not-in-body", "float-not-referenced",
                       "stochastic-without-seed", "no-availability-statement"}
REWRITE_FIELDS = {"rewrite", "replacement", "suggested_text", "revised_text", "new_text"}
OUTCOME = [
    re.compile(r"\b(accept|accepted|acceptance|reject|rejected|rejection|publishable|"
               r"unpublishable)\b", re.I),
    re.compile(r"\b(major|minor) revisions?\b", re.I),
    re.compile(r"\b(score|rating|grade)\b", re.I),
    re.compile(r"\b\d+(?:\.\d+)?\s*(?:/|out of)\s*(?:5|10|100)\b", re.I),
    re.compile(r"\b(chances?|probability|likelihood|odds)\s+(?:of|that)\s+(?:the paper|this paper|"
               r"the manuscript|acceptance|publication|being (?:accepted|published))", re.I),
]
DOI = re.compile(r"\b10\.\d{4,9}/\S+")
URL = re.compile(r"https?://|www\.", re.I)
AUTHOR_YEAR = re.compile(r"\b[A-Z][A-Za-z'-]+(?: et al\.?| and [A-Z][A-Za-z'-]+)?,? \(?(?:19|20)\d{2}[a-z]?\)?")
CITE = re.compile(r"\\cite[a-zA-Z]*\*?(?:\[[^\]]*\]){0,2}\{([^}]*)\}")


MAX_SPAN = 10   # a location covers at most this many lines


def coverage_text(value) -> str:
    """coverage.read / coverage.not_read as one string: a string as it is, a
    list of strings joined with '; ' (never a Python repr)."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (list, tuple)):
        return "; ".join(str(v).strip() for v in value if str(v).strip())
    return ""


def loc_problem(loc) -> str | None:
    """Why a location is malformed, with how to fix it; None if it is well formed."""
    how = ('use {"file": "main.tex", "line": 42} or {"file": "main.tex", "lines": [40, 43]} '
           f"(at most {MAX_SPAN} lines)")
    if not isinstance(loc, dict) or not loc.get("file"):
        return f"has no file; {how}"
    if loc.get("line") is None and loc.get("lines") is None:
        return ("has no line number (\"line\" is missing or null). For a passage, " + how +
                '. A location for the whole manuscript, {"file": "main.tex", "scope": '
                '"manuscript"}, is allowed only for a deterministic absence finding of '
                "scan_manuscript.py (no-availability-statement); a "
                "judgement about the whole paper must cite the line(s) it rests on, for "
                "example the abstract or conclusions")
    if loc.get("line") is not None:
        if not isinstance(loc["line"], int) or isinstance(loc["line"], bool):
            return f"\"line\" must be a whole number; {how}"
        return None
    ls = loc["lines"]
    if not (isinstance(ls, list) and len(ls) == 2 and all(isinstance(x, int) for x in ls)):
        return f"\"lines\" must be a list of two whole numbers; {how}"
    a, b = ls
    if a > b:
        return f"\"lines\" [{a}, {b}] runs backwards; give [first, last]"
    if b - a >= MAX_SPAN:
        return (f"\"lines\" [{a}, {b}] spans {b - a + 1} lines (max {MAX_SPAN}); cite the "
                "lines the quote is on")
    return None


def norm(text: str) -> str:
    return " ".join(text.split())


def words(text: str) -> int:
    return len(text.split())


class ManuscriptLines:
    def __init__(self, main):
        self.ms = sm.Manuscript(main)
        self.by_file = {}
        for f, n, raw, _ in self.ms.lines:
            self.by_file.setdefault(f, {})[n] = raw
        text = "\n".join(c for _, _, _, c in self.ms.lines)
        self.cited = {k.strip() for m in CITE.finditer(text) for k in m.group(1).split(",")}
        self.cited |= {m.group(1).strip() for m in re.finditer(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", text)}

    def span(self, loc):
        """Return the text of the cited line(s), or None if they do not exist."""
        lines = self.by_file.get(loc.get("file"))
        if lines is None:
            return None
        if "line" in loc and loc["line"] is not None:
            nums = [loc["line"]]
        elif "lines" in loc and isinstance(loc["lines"], list) and len(loc["lines"]) == 2:
            a, b = loc["lines"]
            if not (isinstance(a, int) and isinstance(b, int) and a <= b and b - a < 10):
                return None
            nums = list(range(a, b + 1))
        else:
            return None
        if any(n not in lines for n in nums):
            return None
        return " ".join(lines[n] for n in nums)


def authored_texts(review):
    """(where, text) for every field the reviewer wrote (not quotes)."""
    out = []
    for k in ("summary",):
        if isinstance(review.get(k), str):
            out.append((k, review[k]))
    cov = review.get("coverage", {})
    if isinstance(cov, dict):
        out += [(f"coverage.{k}", coverage_text(v)) for k, v in cov.items()
                if coverage_text(v)]
    for ax, v in (review.get("axes") or {}).items():
        if isinstance(v, dict) and isinstance(v.get("reason"), str):
            out.append((f"axes.{ax}.reason", v["reason"]))
    for f in review.get("findings") or []:
        for k in ("problem", "request"):
            if isinstance(f.get(k), str):
                out.append((f"{f.get('id')}.{k}", f[k]))
    for d in review.get("dismissed") or []:
        if isinstance(d.get("reason"), str):
            out.append((f"dismissed.{d.get('rule')}.reason", d["reason"]))
    return out


def validate(review: dict, main: str) -> list[str]:
    fails = []
    ml = ManuscriptLines(main)
    scan = sm.scan(main)
    findings = review.get("findings")
    if not isinstance(findings, list):
        return ["R2 'findings' must be a list"]

    # R11
    if not str(review.get("standing", "")).strip():
        fails.append("R11 'standing' is missing: state that the user is the author or has the "
                     "author's permission")
    cov = review.get("coverage")
    if not isinstance(cov, dict) or not coverage_text(cov.get("read")):
        fails.append("R11 'coverage.read' is missing: state what was read, as a string or "
                     "a list of strings, e.g. \"read\": [\"abstract\", \"sections 1-4\"]")
    elif any(v is not None and not isinstance(v, (str, list)) for v in cov.values()):
        fails.append("R11 coverage values must be strings or lists of strings")

    # R2
    ids = [f.get("id") for f in findings]
    if len(set(ids)) != len(ids):
        fails.append("R2 finding ids are not unique")
    for f in findings:
        fid = f.get("id", "?")
        for k in ("id", "axis", "kind", "severity", "location", "problem", "request"):
            if not f.get(k):
                fails.append(f"R2 {fid}: missing '{k}'")
        if f.get("axis") not in sm.AXES:
            fails.append(f"R2 {fid}: axis must be one of A1..A6")
        if f.get("kind") not in KINDS:
            fails.append(f"R2 {fid}: kind must be deterministic or judgement")
        if f.get("severity") not in SEVERITIES:
            fails.append(f"R2 {fid}: severity must be major or minor")

    # R1
    axes = review.get("axes") or {}
    for ax in sm.AXES:
        v = axes.get(ax)
        status = v.get("status") if isinstance(v, dict) else None
        n = sum(1 for f in findings if f.get("axis") == ax)
        if status not in STATUSES:
            fails.append(f"R1 {ax}: status must be one of {sorted(STATUSES)}")
        elif status == "findings listed" and n == 0:
            fails.append(f"R1 {ax}: 'findings listed' but no finding has axis {ax}")
        elif status != "findings listed" and n > 0:
            fails.append(f"R1 {ax}: status '{status}' but {n} finding(s) have axis {ax}")
        if status == "could not assess" and not str(v.get("reason", "")).strip():
            fails.append(f"R1 {ax}: 'could not assess' needs a reason")

    # R3, R4, R5
    scanner_det = [s for s in scan["findings"] if s["kind"] == "deterministic"]
    scan_keys = {(s["rule"], s["file"], s["line"]) for s in scanner_det}
    reported = set()
    for f in findings:
        fid = f.get("id", "?")
        loc = f.get("location") or {}
        locs = [("location", loc, f.get("evidence"))]
        for i, r in enumerate(f.get("related") or []):
            locs.append((f"related[{i}]", r, r.get("evidence")))
        absence = loc.get("scope") == "manuscript"
        for where, l, ev in locs:
            if where == "location" and absence:
                if f.get("kind") != "deterministic" or f.get("rule") not in DETERMINISTIC_RULES:
                    fails.append(f"R3 {fid}: a whole-manuscript location is allowed only for a "
                                 f"deterministic absence rule")
                continue
            problem = loc_problem(l)
            if problem:
                fails.append(f"R3 {fid}: {where} {json.dumps(l)} {problem}")
                continue
            text = ml.span(l)
            if text is None:
                fails.append(f"R3 {fid}: {where} {json.dumps(l)} does not exist in the "
                             f"manuscript (check the file name and that the line numbers are "
                             f"within the file; {', '.join(sorted(ml.by_file))} were read)")
                continue
            if not isinstance(ev, str) or not ev.strip():
                fails.append(f"R4 {fid}: {where} has no quoted evidence")
                continue
            if words(ev) > 25:
                fails.append(f"R4 {fid}: {where} quote has {words(ev)} words (max 25)")
            if norm(ev) not in norm(text):
                fails.append(f"R4 {fid}: {where} quote is not found verbatim at "
                             f"{l.get('file')}:{l.get('line', l.get('lines'))}")
        if f.get("kind") == "deterministic":
            rule = f.get("rule")
            key = (rule, loc.get("file"), None if absence else loc.get("line"))
            if rule not in DETERMINISTIC_RULES or key not in scan_keys:
                fails.append(f"R5 {fid}: marked deterministic, but scan_manuscript.py reports no "
                             f"'{rule}' at {loc.get('file')}:{loc.get('line', 'manuscript')}; "
                             f"report it as judgement")
            reported.add(key)
        elif f.get("rule") in DETERMINISTIC_RULES:
            fails.append(f"R5 {fid}: judgement finding uses the deterministic rule '{f['rule']}'")

    # R6
    dismissed = set()
    for d in review.get("dismissed") or []:
        if not str(d.get("reason", "")).strip():
            fails.append(f"R6 dismissed {d.get('rule')}: a reason is required")
        dismissed.add((d.get("rule"), d.get("file"), d.get("line")))
    for s in scanner_det:
        key = (s["rule"], s["file"], s["line"])
        if key not in reported and key not in dismissed:
            fails.append(f"R6 scanner finding {s['rule']} at {s['file']}:{s['line'] or 'manuscript'} "
                         f"is neither reported nor dismissed with a reason")

    # R7, R8, R9
    for where, text in authored_texts(review):
        for pat in OUTCOME:
            m = pat.search(text)
            if m:
                fails.append(f"R7 {where}: '{m.group(0)}' (no outcome, recommendation, score "
                             f"or rating)")
        for pat, what in ((DOI, "DOI"), (URL, "URL"), (AUTHOR_YEAR, "author-year citation")):
            m = pat.search(text)
            if m:
                fails.append(f"R8 {where}: {what} '{m.group(0)}' (the review adds no references)")
        for m in CITE.finditer(text):
            for k in m.group(1).split(","):
                if k.strip() and k.strip() not in ml.cited:
                    fails.append(f"R8 {where}: \\cite{{{k.strip()}}} is not cited in the "
                                 f"manuscript (the review adds no references)")
    for f in findings:
        fid = f.get("id", "?")
        for k in ("problem", "request"):
            if isinstance(f.get(k), str) and words(f[k]) > 60:
                fails.append(f"R9 {fid}: {k} has {words(f[k])} words (max 60; describe the "
                             f"fix, do not write it)")
        bad = REWRITE_FIELDS & set(f)
        if bad:
            fails.append(f"R9 {fid}: field(s) {sorted(bad)} not allowed (no replacement text)")
    if REWRITE_FIELDS & set(review):
        fails.append("R9 review: replacement-text fields are not allowed")

    # R10
    rev = review.get("revisions") or []
    if len(rev) > 10:
        fails.append(f"R10 {len(rev)} revisions listed (max 10)")
    for r in rev:
        if r not in ids:
            fails.append(f"R10 revision '{r}' names no finding")
    return fails


def render_md(review: dict) -> str:
    fs = review["findings"]
    by_id = {f["id"]: f for f in fs}

    def loc_text(l):
        if l.get("scope") == "manuscript":
            return f"`{l['file']}` (whole manuscript)"
        if "lines" in l:
            return f"`{l['file']}:{l['lines'][0]}-{l['lines'][1]}`"
        return f"`{l['file']}:{l['line']}`"

    lines = [f"# Review of `{review.get('manuscript', 'manuscript')}`", ""]
    if review.get("label"):
        lines += [f"> {review['label']}", ""]
    lines += [f"- Standing: {review['standing']}",
              f"- Read: {coverage_text(review['coverage']['read'])}"]
    if coverage_text(review["coverage"].get("not_read")):
        lines.append(f"- Not read: {coverage_text(review['coverage']['not_read'])}")
    det = sum(1 for f in fs if f["kind"] == "deterministic")
    lines += [f"- Findings: {len(fs)} ({det} deterministic from `scan_manuscript.py`, "
              f"{len(fs) - det} judgement)", ""]
    if review.get("summary"):
        lines += ["## Summary", "", review["summary"], ""]
    for ax, name in sm.AXES.items():
        a = review["axes"][ax]
        lines += [f"## {ax} {name}: {a['status']}", ""]
        if a.get("reason"):
            lines += [a["reason"], ""]
        for f in [f for f in fs if f["axis"] == ax]:
            tag = f"deterministic: `{f['rule']}`" if f["kind"] == "deterministic" else "judgement"
            lines.append(f"**{f['id']}** ({f['severity']}; {tag}) at {loc_text(f['location'])}")
            lines.append("")
            if f.get("evidence") and f["location"].get("scope") != "manuscript":
                lines.append(f"> {f['evidence']}")
                lines.append("")
            for r in f.get("related") or []:
                lines.append(f"Related, {loc_text(r)}:")
                lines.append("")
                lines.append(f"> {r['evidence']}")
                lines.append("")
            lines += [f"- Problem: {f['problem']}", f"- Request: {f['request']}", ""]
    if review.get("dismissed"):
        lines += ["## Scanner findings not reported", ""]
        for d in review["dismissed"]:
            lines.append(f"- `{d['rule']}` at `{d['file']}:{d['line']}`: {d['reason']}")
        lines.append("")
    if review.get("revisions"):
        lines += ["## Prioritised revisions", ""]
        for i, r in enumerate(review["revisions"], 1):
            lines.append(f"{i}. {r} ({by_id[r]['axis']}): {by_id[r]['request']}")
        lines.append("")
    lines += ["## Limits", "",
              "- Deterministic findings come from `scan_manuscript.py` pattern checks. Judgement "
              "findings are the reviewer's reading; each cites the text it rests on.",
              "- This review gives no score and no prediction of any editorial decision. It does "
              "not check figures, data or code, and it does not rewrite the paper.",
              "- \"No issues found\" means none were found on the reading described above, not "
              "that none exist.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Validate and render a six-axis review.")
    p.add_argument("review")
    p.add_argument("manuscript", help="the manuscript's main .tex file")
    p.add_argument("--md", help="write the rendered review here (only if valid)")
    args = p.parse_args(argv)
    try:
        with open(args.review, encoding="utf-8") as fh:
            review = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"error: cannot read review: {exc}", file=sys.stderr)
        return 2
    if not os.path.isfile(args.manuscript):
        print(f"error: {args.manuscript} not found", file=sys.stderr)
        return 2
    fails = validate(review, args.manuscript)
    if fails:
        print(f"INVALID: {len(fails)} problem(s)")
        for f in fails:
            print(f"  {f}")
        print(f"Check complete: review is INVALID ({len(fails)} problem(s) listed above); "
              + ("no Markdown written. " if args.md else "")
              + "Exit code 1. Fix review.json and run again; the schema is in SKILL.md.")
        return 1
    print(f"VALID: {len(review['findings'])} finding(s), all anchored and checked")
    if args.md:
        root = os.path.dirname(os.path.abspath(args.manuscript)) + os.sep
        if os.path.abspath(args.md).startswith(root):
            print("error: refusing to write into the manuscript folder", file=sys.stderr)
            return 2
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(render_md(review))
    print(f"Check complete: review is valid, {len(review['findings'])} finding(s). "
          + (f"Markdown written to {args.md}." if args.md else
             "No Markdown written (add --md FILE)."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
