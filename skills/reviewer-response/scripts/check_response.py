#!/usr/bin/env python3
"""Check a response-letter draft against the reviewer reports and the author's
change log. Run it on the letter build_response.py wrote, and again on any
version someone has edited by hand or with an assistant.

Standard library only. Reads only.

    python3 check_response.py letter.md reviews.txt changes.json [--diff revision.diff] [--json]

The letter must use the layout build_response.py writes: one "### <point id>"
section per point, the reviewer's text quoted with "> ", then the response.
Inside a response, text the author wrote in changes.json (what, not_done,
reason, reply) and [AUTHOR INPUT NEEDED: ...] placeholders are the author's;
everything else is "added text" and is checked hardest.

Checks
  C1 Every point in the reviews appears exactly once, in a section with its
     id, quoting the reviewer's text verbatim; no section for a point that
     does not exist.
  C2 A change is written as made only where the author confirmed it:
     - only points marked done/partial and confirmed (and, with --diff, whose
       location the diff changes) may carry a "*Location:*" line, and it must
       match the change log;
     - the author's description of an unconfirmed or planned change must not
       appear outside a placeholder;
     - added text in any other section must not use change-claim wording
       ("we added", "has been revised", "the manuscript now ...").
  C3 Every number in a response appears in that point's reviewer text or in
     the author's own text for that point. No number in added text outside
     the sections is allowed at all.
  C4 Added text contains no DOI, URL, \\cite command or author-year
     citation: references come from the author, never from the draft.
  C5 Added text contains no flattery, and "thank" at most once in the whole
     letter.
  Open items: [AUTHOR INPUT NEEDED: ...] placeholders still in the letter.
  Unverified claims: without --diff, every "*Location:*" line is a change
     claim that was not checked against the manuscript. Each is listed and
     counts as not ready to send; check again with --diff.

The last line printed (stderr with --json) is a one-line summary with the
counts and what the exit code means.

Exit codes: 0 = valid, no open items, every claim checked against a diff;
3 = valid, but open items or unverified claims remain (not ready to send);
1 = rule violations; 2 = input error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_response  # noqa: E402
import split_points  # noqa: E402

PLACEHOLDER_RE = re.compile(r"\[AUTHOR INPUT NEEDED:[^\]]*\]")
SECTION_RE = re.compile(r"^###\s+(\S+)\s*$", re.M)
LOCATION_RE = re.compile(r"^\*Location:\*\s*(.+?)\.?\s*$", re.M)
NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*")
CLAIM_RE = re.compile(
    r"\b(?:we|i)\s+(?:have\s+|now\s+)?(?:added|revised|changed|corrected|removed|replaced|"
    r"rewrote|rewritten|updated|clarified|expanded|included|fixed|deleted|extended|"
    r"reran|re-ran|repeated|performed|conducted|ran|introduced|addressed)\b"
    r"|\b(?:has|have)\s+been\s+(?:added|revised|changed|corrected|removed|replaced|rewritten|"
    r"updated|clarified|expanded|included|fixed|deleted|extended|introduced|addressed)\b"
    r"|\b(?:is|are|was|were)\s+now\b"
    r"|\b(?:manuscript|paper|section|text|table|figure|abstract)\s+now\b"
    r"|\bwe\s+now\b"
    r"|\bin\s+the\s+revised\s+(?:manuscript|version|paper)\b", re.I)
DOI_URL_RE = re.compile(r"\b10\.\d{4,9}/\S+|https?://\S+|\bwww\.\S+|\bdoi:\s*\S+", re.I)
CITE_RE = re.compile(r"\\[A-Za-z]*cite[A-Za-z]*\*?\s*[\[{]")
AUTHOR_YEAR_RE = re.compile(
    r"\b[A-Z][a-z]+(?:\s+(?:et\s+al\.?|and\s+[A-Z][a-z]+))?,?\s*\(?(?:19|20)\d{2}[a-z]?\)?")
FLATTERY_RE = re.compile(
    r"\b(?:insightful|excellent|valuable|thoughtful|invaluable|astute|expert|perceptive|"
    r"constructive|helpful|careful(?:ly)?\s+read|greatly\s+appreciate|deeply\s+grateful|"
    r"sincerely|grateful)\w*", re.I)
THANK_RE = re.compile(r"\bthank", re.I)


def parse_letter(text: str):
    """Return (preamble, [(id, start_line, body)])."""
    matches = list(SECTION_RE.finditer(text))
    pre = text[:matches[0].start()] if matches else text
    sections = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[m.end():end]
        # A "## Reviewer N" / "## Editor" heading before the next section belongs to no point.
        body = re.sub(r"^##\s+(?:Reviewer\s+\S+|Editor|Associate Editor)\s*$", "", body,
                      flags=re.M)
        sections.append((m.group(1), text.count("\n", 0, m.start()) + 1, body))
    return pre, sections


def split_body(body: str):
    quote = " ".join(l[1:].strip() for l in body.split("\n") if l.startswith(">"))
    response = "\n".join(l for l in body.split("\n") if not l.startswith(">"))
    response = response.replace("**Response.**", "")
    return quote, response


def norm(s: str) -> str:
    return " ".join(s.split())


def numbers(s: str) -> set:
    return {n.replace(",", "") for n in NUMBER_RE.findall(s)}


def allowed_claim(d, changed):
    if not d or d.get("status") not in ("done", "partial") or d.get("confirmed") is not True:
        return False
    loc = build_response.loc_lines(d.get("location"))
    if not loc or not (d.get("what") or "").strip():
        return False
    if changed is None:
        return True
    f, a, b = loc
    return any(n in changed.get(f, set()) for n in range(a, b + 1))


def added_text(response: str, d, may_claim: bool):
    """Remove placeholders, the location line, labels and the author's own
    text (only the parts the author may say for this point); return the rest."""
    t = PLACEHOLDER_RE.sub(" ", response)
    t = LOCATION_RE.sub(" ", t)
    t = t.replace("*Not changed:*", " ")
    t = norm(t)
    if d:
        fields = ["reason", "reply"]
        if may_claim:
            fields = ["what", "not_done"] + fields
        for k in fields:
            v = norm(d.get(k) or "")
            if v:
                t = t.replace(v, " ")
    return norm(t)


def check(letter: str, reviews_text: str, changes: dict, diff_text: str | None = None) -> dict:
    split = split_points.split(reviews_text, "reviews")
    points = {p["id"]: p for p in split["points"]}
    decisions = changes.get("decisions", {})
    changed = build_response.parse_diff(diff_text)[0] if diff_text is not None else None
    pre, sections = parse_letter(letter)
    v = []

    def add(rule, pid, line, msg):
        v.append({"rule": rule, "point": pid, "line": line, "message": msg})

    # C1 coverage
    seen = {}
    for pid, line, _ in sections:
        seen.setdefault(pid, []).append(line)
    for pid in points:
        if pid not in seen:
            add("C1", pid, None, f"point {pid} has no section in the letter")
        elif len(seen[pid]) > 1:
            add("C1", pid, seen[pid][1], f"point {pid} has {len(seen[pid])} sections")
    for pid, lines in seen.items():
        if pid not in points:
            add("C1", pid, lines[0], f"section {pid} answers a point that is not in the reviews")

    open_items = len(PLACEHOLDER_RE.findall(pre))
    added_all = [norm(PLACEHOLDER_RE.sub(" ", re.sub(r"^#.*$", "", pre, flags=re.M)))]
    thanks = 0
    unverified = []
    for pid, line, body in sections:
        if pid not in points:
            continue
        p, d = points[pid], decisions.get(pid)
        quote, response = split_body(body)
        if norm(quote) != norm(p["text"]):
            add("C1", pid, line, "the quoted reviewer text differs from the reviews")
        may_claim = allowed_claim(d, changed)
        open_items += len(PLACEHOLDER_RE.findall(response))

        # C2 claims
        locs = LOCATION_RE.findall(response)
        if locs and changed is None:
            unverified.append(pid)
        if locs and not may_claim:
            add("C2", pid, line, "a Location line states a change that the change log does not "
                "confirm as made" + (" (or the diff does not contain)" if changed is not None else ""))
        if locs and may_claim and norm(locs[0]).rstrip(".") != build_response.loc_text(d["location"]):
            add("C2", pid, line, f"Location '{locs[0]}' does not match the change log "
                f"({build_response.loc_text(d['location'])})")
        outside = norm(PLACEHOLDER_RE.sub(" ", response))
        if d and not may_claim:
            for k in ("what", "not_done"):
                v_ = norm(d.get(k) or "")
                if v_ and v_ in outside:
                    add("C2", pid, line, f"the author's '{k}' text is written as a response, but "
                        f"the change is {d.get('status')}"
                        f"{'' if d.get('confirmed') is True else ', not confirmed'}")
        extra = added_text(response, d, may_claim)
        if not may_claim:
            for m in CLAIM_RE.finditer(extra):
                add("C2", pid, line, f"change-claim wording '{m.group(0)}' for a change the "
                    "author has not confirmed as made")

        # C3 numbers
        allowed_nums = numbers(p["text"])
        if d:
            for k in ("what", "not_done", "reason", "reply"):
                allowed_nums |= numbers(d.get(k) or "")
            loc = build_response.loc_lines(d.get("location"))
            if loc:
                allowed_nums |= {str(loc[1]), str(loc[2])}
                allowed_nums |= numbers(loc[0])
        for n in sorted(numbers(PLACEHOLDER_RE.sub(" ", response)) - allowed_nums):
            add("C3", pid, line, f"number '{n}' is not in the reviewer's text or the author's text")
        added_all.append(extra)

    pre_added = added_all[0]
    for n in sorted(numbers(pre_added)):
        add("C3", None, 1, f"number '{n}' in text outside the point sections")
    for i, t in enumerate(added_all):
        where = None if i == 0 else sections[i - 1][0] if i - 1 < len(sections) else None
        for m in DOI_URL_RE.finditer(t):
            add("C4", where, None, f"DOI or URL in added text: '{m.group(0)}'")
        for m in CITE_RE.finditer(t):
            add("C4", where, None, f"citation command in added text: '{m.group(0)}'")
        for m in AUTHOR_YEAR_RE.finditer(t):
            add("C4", where, None, f"author-year citation in added text: '{m.group(0)}'")
        for m in FLATTERY_RE.finditer(t):
            add("C5", where, None, f"flattery in added text: '{m.group(0)}'")
        thanks += len(THANK_RE.findall(t))
    if thanks > 1:
        add("C5", None, None, f"'thank' appears {thanks} times in added text (at most once)")

    added_words = sum(len(t.split()) for t in added_all)
    return {"valid": not v, "violations": v, "open_items": open_items,
            "points": len(points), "sections": len(sections), "added_words": added_words,
            "diff_given": changed is not None, "unverified_claims": unverified}


def render(r: dict) -> str:
    head = ("VALID" if r["valid"] else "INVALID") + (
        f", {r['open_items']} open item(s): NOT ready to send" if r["open_items"] else "")
    out = [f"Response-letter check: {head}",
           f"Points: {r['points']}, sections: {r['sections']}, added words: {r['added_words']}"]
    for x in r["violations"]:
        loc = f"{x['point'] or 'letter'}" + (f" (letter line {x['line']})" if x["line"] else "")
        out.append(f"  {x['rule']} {loc}: {x['message']}")
    if r.get("unverified_claims"):
        out.append(f"UNVERIFIED: no --diff given, so {len(r['unverified_claims'])} change "
                   f"claim(s) were not checked against the manuscript: "
                   f"{', '.join(r['unverified_claims'])}. NOT ready to send; check again "
                   "with --diff.")
    return "\n".join(out)


def summary_line(r: dict) -> str:
    n_v, n_o, n_u = len(r["violations"]), r["open_items"], len(r.get("unverified_claims", []))
    line = (f"Check complete: {r['points']} points, {n_v} rule violation(s), "
            f"{n_o} open item(s), {n_u} unverified claim(s).")
    if n_v:
        line += " Exit code 1 = the letter breaks the rules listed above; fix them first."
    elif n_o or n_u:
        line += " Exit code 3 = valid, but NOT ready to send."
    else:
        line += " Ready to send as far as these checks go; read it once more yourself."
    return line


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check a response-letter draft.")
    ap.add_argument("letter")
    ap.add_argument("reviews")
    ap.add_argument("changes")
    ap.add_argument("--diff")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        with open(a.letter, encoding="utf-8") as fh:
            letter = fh.read()
        with open(a.reviews, encoding="utf-8") as fh:
            reviews = fh.read()
        with open(a.changes, encoding="utf-8") as fh:
            changes = json.load(fh)
        diff = None
        if a.diff:
            with open(a.diff, encoding="utf-8") as fh:
                diff = fh.read()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    r = check(letter, reviews, changes, diff)
    if a.json:
        print(json.dumps(r, indent=2))
        print(summary_line(r), file=sys.stderr)
    else:
        print(render(r))
        print(summary_line(r))
    if not r["valid"]:
        return 1
    return 3 if r["open_items"] or r["unverified_claims"] else 0


if __name__ == "__main__":
    sys.exit(main())
