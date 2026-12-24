#!/usr/bin/env python3
"""Split reviewer reports into numbered points, without losing any text.

Standard library only. Read-only.

    python3 split_points.py reviews.txt [--json points.json]
    python3 split_points.py reviews.txt --changes-template changes.json

Input: a plain-text file. A line "Reviewer N" (also "Referee N",
"Reviewer #N", "Reviewer N:") starts a reviewer's report. A line "Editor"
(also "Editor's comments", "Handling Editor", "Editor-in-Chief",
"Comments from the Editor") starts the editor's comments, with ids E.<n>;
a line "Associate Editor" (also "AE", "Comments from the Associate Editor")
starts the associate editor's comments, with ids AE.<n>. Inside each part,
a line starting with "1." / "1)" / "(1)" starts point N; the point runs
until the next numbered line or the next heading. Text before the first
numbered point is kept as point 0 (the general comments).

Text before the first heading is the file's preamble and is not a point.
It is never dropped silently: its line numbers are returned as
preamble_lines and a WARNING is printed, because editor text without an
"Editor" heading would otherwise go unanswered.

Output: one entry per point with id (R<reviewer>.<point>, E.<point> or
AE.<point>), reviewer (a number, "E" or "AE"), number, text, and the source
lines. A coverage check confirms that every non-blank line after the first
heading belongs to exactly one point. The user (or agent) may split or
merge points afterwards by editing the JSON; ids must stay unique.

--changes-template FILE writes a changes.json skeleton with one empty
decision per point and a field guide, for the author to fill in. It never
overwrites an existing file.

Exit codes: 0 = all text covered; 1 = some text not covered; 2 = input error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

REVIEWER = re.compile(r"^\s*(?:Reviewer|Referee)\s*#?\s*(\d+)\s*:?\s*$", re.I)
NUMBERED = re.compile(r"^\s*(?:\((\d+)\)|(\d+)[.)])\s+(.*)$")
_COMMENTS = r"(?:'s)?(?:\s+(?:comments?|report|remarks))?"
ASSOCIATE_EDITOR = re.compile(
    r"^\s*(?:(?:comments?|report|remarks)\s+(?:from|of|by)\s+the\s+)?"
    r"(?:associate\s+editor|AE)" + _COMMENTS + r"\s*:?\s*$", re.I)
EDITOR = re.compile(
    r"^\s*(?:(?:comments?|report|remarks)\s+(?:from|of|by)\s+the\s+)?"
    r"(?:(?:handling|academic|guest|senior|area|managing)\s+)?editor(?:[- ]in[- ]chief)?"
    + _COMMENTS + r"\s*:?\s*$", re.I)
LABELS = {"E": "Editor", "AE": "Associate Editor"}


def heading(line: str):
    """Reviewer number, "E" or "AE" if the line is a part heading, else None."""
    m = REVIEWER.match(line)
    if m:
        return int(m.group(1))
    if ASSOCIATE_EDITOR.match(line):
        return "AE"
    if EDITOR.match(line):
        return "E"
    return None


def label(reviewer) -> str:
    """Heading text for a part: "Reviewer 2", "Editor", "Associate Editor"."""
    return LABELS.get(reviewer, f"Reviewer {reviewer}")


def point_id(reviewer, number: int) -> str:
    return f"{reviewer}.{number}" if reviewer in LABELS else f"R{reviewer}.{number}"


def split(text: str, source: str = "reviews.txt") -> dict:
    points, reviewer, current = [], None, None
    covered, content_lines, preamble = set(), set(), []

    def close():
        if current and current["text_lines"]:
            body = " ".join(" ".join(current["text_lines"]).split())
            points.append({"id": point_id(current["reviewer"], current["number"]),
                           "reviewer": current["reviewer"], "number": current["number"],
                           "text": body,
                           "source": {"file": source,
                                      "lines": [current["first"], current["last"]]}})

    for n, line in enumerate(text.split("\n"), 1):
        h = heading(line)
        if h is not None:
            close()
            reviewer, current = h, None
            covered.add(n)
            content_lines.add(n)
            continue
        if reviewer is None:
            if line.strip():
                preamble.append(n)
            continue
        if line.strip():
            content_lines.add(n)
        num = NUMBERED.match(line)
        if num:
            close()
            current = {"reviewer": reviewer, "number": int(num.group(1) or num.group(2)),
                       "text_lines": [num.group(3)], "first": n, "last": n}
            covered.add(n)
            continue
        if not line.strip():
            continue
        if current is None:
            current = {"reviewer": reviewer, "number": 0, "text_lines": [], "first": n, "last": n}
        current["text_lines"].append(line.strip())
        current["last"] = n
        covered.add(n)
    close()
    ids = [p["id"] for p in points]
    dups = sorted({i for i in ids if ids.count(i) > 1})
    return {"points": points, "uncovered_lines": sorted(content_lines - covered),
            "duplicate_ids": dups, "preamble_lines": preamble}


def preamble_warning(result: dict, text: str) -> str:
    """A loud, actionable warning about text before the first heading, or ''."""
    lines = result.get("preamble_lines") or []
    if not lines:
        return ""
    all_lines = text.split("\n")
    start = " ".join(" ".join(all_lines[n - 1].strip() for n in lines[:3]).split())
    start = start[:90] + (" ..." if len(start) > 90 else "")
    return (f"WARNING: {len(lines)} line(s) of text before the first heading "
            f"(lines {lines[0]}-{lines[-1]}) are NOT part of any point and get no "
            f"response: \"{start}\". If this is the editor's or associate editor's text, "
            "put a line \"Editor\" or \"Associate Editor\" above it and run again.")


FIELD_GUIDE = {
    "how_to_use": "Fill in one entry under decisions for every point id. Keys that start "
                  "with an underscore are ignored, so _point (the start of the reviewer's "
                  "text) can stay. Leave status empty until you have decided; the letter "
                  "then shows [AUTHOR INPUT NEEDED] for that point.",
    "status": "One of: done, partial, declined, noted, planned.",
    "done": "The change is in the revised manuscript. Needs confirmed, location and what.",
    "partial": "Part of the request was changed. Needs confirmed, location, what and "
               "not_done.",
    "declined": "No change. Needs reason.",
    "noted": "No change was asked for or claimed. Needs reply.",
    "planned": "Not made yet. Never written as made; the letter shows a placeholder.",
    "confirmed": "true only after you have checked that the change is in the revised file. "
                 "Anything else keeps the point open.",
    "location": "Where the change is in the REVISED file: {\"file\": \"revised.tex\", "
                "\"lines\": [30, 33]} or {\"file\": \"revised.tex\", \"line\": 52}. The file "
                "name must match the name in the diff.",
    "what": "Your own description of the change; it is copied into the letter word for word.",
    "not_done": "For partial: what was not changed, and why.",
    "reason": "For declined: your reason, copied word for word.",
    "reply": "For noted: your reply, copied word for word.",
}


def changes_template(result: dict, manuscript: str = "revised.tex") -> dict:
    """A changes.json skeleton: one empty decision per point, plus a field guide."""
    return {"_field_guide": FIELD_GUIDE,
            "manuscript": manuscript,
            "decisions": {p["id"]: {"_point": p["text"][:100] + ("..." if len(p["text"]) > 100 else ""),
                                    "status": "", "confirmed": False,
                                    "location": {"file": manuscript, "lines": [0, 0]},
                                    "what": "", "not_done": "", "reason": "", "reply": ""}
                          for p in result["points"]}}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Split reviewer reports into numbered points.")
    p.add_argument("reviews")
    p.add_argument("--json", help="write the points as JSON to this file")
    p.add_argument("--changes-template", metavar="FILE",
                   help="write a changes.json skeleton (one empty decision per point) "
                        "to FILE; never overwrites")
    p.add_argument("--manuscript", default="revised.tex",
                   help="revised file name for the template's locations (default revised.tex)")
    args = p.parse_args(argv)
    try:
        with open(args.reviews, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = split(text, os.path.basename(args.reviews))
    if args.changes_template:
        if os.path.exists(args.changes_template):
            print(f"error: {args.changes_template} exists; not overwriting it", file=sys.stderr)
            return 2
        parent = os.path.dirname(os.path.abspath(args.changes_template))
        os.makedirs(parent, exist_ok=True)
        with open(args.changes_template, "w", encoding="utf-8") as fh:
            json.dump(changes_template(result, args.manuscript), fh, indent=2)
            fh.write("\n")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
            fh.write("\n")
    for pt in result["points"]:
        a, b = pt["source"]["lines"]
        print(f"{pt['id']:>6}  lines {a}-{b}  {pt['text'][:70]}")
    ok = not result["uncovered_lines"] and not result["duplicate_ids"]
    warning = preamble_warning(result, text)
    if warning:
        print(warning, file=sys.stderr)
    print(f"{len(result['points'])} point(s); "
          + ("all text after the first heading covered" if ok else
             f"NOT COVERED: lines {result['uncovered_lines']}; duplicate ids {result['duplicate_ids']}")
          + (f"; {len(result['preamble_lines'])} preamble line(s) not answered (see WARNING)"
             if warning else "")
          + (f"; template written to {args.changes_template}" if args.changes_template else ""))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
