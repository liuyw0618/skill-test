#!/usr/bin/env python3
"""Split reviewer reports into numbered points, without losing any text.

Standard library only. Read-only.

    python3 split_points.py reviews.txt [--json points.json]

Input: a plain-text file. A line "Reviewer N" (also "Referee N",
"Reviewer #N", "Reviewer N:") starts a reviewer's report. Inside a report,
a line starting with "1." / "1)" / "(1)" starts point N; the point runs
until the next numbered line or the next reviewer heading. Text before the
first numbered point is kept as point 0 (the reviewer's general comments).
Text before the first reviewer heading is the file's preamble and is not a
point.

Output: one entry per point with id (R<reviewer>.<point>), reviewer,
number, text, and the source lines. A coverage check confirms that every
non-blank line after the first reviewer heading belongs to exactly one
point. The user (or agent) may split or merge points afterwards by editing
the JSON; ids must stay unique.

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


def split(text: str, source: str = "reviews.txt") -> dict:
    points, reviewer, current = [], None, None
    covered, content_lines = set(), set()

    def close():
        if current and current["text_lines"]:
            body = " ".join(" ".join(current["text_lines"]).split())
            points.append({"id": f"R{current['reviewer']}.{current['number']}",
                           "reviewer": current["reviewer"], "number": current["number"],
                           "text": body,
                           "source": {"file": source,
                                      "lines": [current["first"], current["last"]]}})

    for n, line in enumerate(text.split("\n"), 1):
        m = REVIEWER.match(line)
        if m:
            close()
            reviewer, current = int(m.group(1)), None
            covered.add(n)
            content_lines.add(n)
            continue
        if reviewer is None:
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
            "duplicate_ids": dups}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Split reviewer reports into numbered points.")
    p.add_argument("reviews")
    p.add_argument("--json")
    args = p.parse_args(argv)
    try:
        with open(args.reviews, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = split(text, os.path.basename(args.reviews))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
            fh.write("\n")
    for pt in result["points"]:
        a, b = pt["source"]["lines"]
        print(f"{pt['id']:>6}  lines {a}-{b}  {pt['text'][:70]}")
    ok = not result["uncovered_lines"] and not result["duplicate_ids"]
    print(f"{len(result['points'])} point(s); "
          + ("all text covered" if ok else
             f"NOT COVERED: lines {result['uncovered_lines']}; duplicate ids {result['duplicate_ids']}"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
