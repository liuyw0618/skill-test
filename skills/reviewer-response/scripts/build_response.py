#!/usr/bin/env python3
"""Build a response matrix and a response-letter draft from the author's
change log. The letter contains only the reviewers' own words and the
author's own words; everything else is fixed template text.

Standard library only. Reads the inputs; writes only into --out.

    python3 build_response.py reviews.txt changes.json --out DIR [--diff revision.diff]

Inputs
  reviews.txt   reviewer reports (see split_points.py for the format)
  changes.json  the author's decisions, one per point id:
                  {"status": "done", "confirmed": true,
                   "location": {"file": "revised.tex", "lines": [30, 33]},
                   "what": "<author's own description of the change>"}
                  {"status": "partial", "confirmed": true, "location": ..., "what": ...,
                   "not_done": "<what was not changed, and why>"}
                  {"status": "declined", "reason": "<author's reason>"}
                  {"status": "noted", "reply": "<author's reply>"}     (no change claimed)
                  {"status": "planned", "what": ...}                    (not made yet)
  revision.diff optional unified diff from the original to the revised
                manuscript; used to check that every claimed change is there.
                Without it, every change written as made is marked
                UNVERIFIED (a banner at the top of the letter and an
                [AUTHOR INPUT NEEDED: UNVERIFIED ...] line in the point), and
                each counts as an open item.

To start a changes.json, run
    python3 split_points.py reviews.txt --changes-template changes.json

What the letter says for each point (state in the matrix):
  made          done + confirmed (+ inside the diff, if one is given):
                the author's "what", then the location
  partly made   partial + confirmed (+ in the diff): "what", location,
                and the author's "not_done"
  declined      the author's reason
  noted         the author's reply
  otherwise     [AUTHOR INPUT NEEDED: ...] with the reason: not confirmed,
                planned but not made, location not in the diff, required
                text missing, or no decision. A change is never written as
                made unless the author confirmed it.

No sentence is generated about experiments, data or references. If a
reviewer asks for references, the placeholder says that the Skill suggests
none.

Outputs in --out: points.json, matrix.md, letter.md, consistency.md,
consistency.json.

Exit codes: 0 = letter has no open items; 3 = letter written with open
items ([AUTHOR INPUT NEEDED]); 2 = input error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split_points  # noqa: E402

PLACEHOLDER = "[AUTHOR INPUT NEEDED: {}]"
REFERENCE_REQUEST = re.compile(r"\b(cite|citations?|references?|literature|related work|bibliograph\w*)\b",
                               re.I)
OPENING = ("We thank the reviewers for their comments. Each comment is quoted below, "
           "followed by our response. Line numbers refer to the revised manuscript.")
AUTHOR_FIELDS = ("what", "not_done", "reason", "reply")
UNVERIFIED = ("UNVERIFIED - no diff was given, so this change was not checked against the "
              "revised manuscript. Do not send or copy the response below until it is "
              "verified: build again with --diff (original to revised).")
UNVERIFIED_OPEN = "unverified (no diff)"


def _significant(content: str) -> bool:
    """A changed line counts for the unmentioned-change report unless it is blank
    or a LaTeX comment line; those do not change the typeset manuscript."""
    t = content.strip()
    return bool(t) and not t.startswith("%")


def _runs(lines):
    runs, run = [], []
    for n in sorted(lines):
        if run and n != run[-1] + 1:
            runs.append((run[0], run[-1]))
            run = []
        run.append(n)
    if run:
        runs.append((run[0], run[-1]))
    return runs


def parse_diff(text: str):
    """Return (changed, significant): for each file, the set of new-file line
    numbers the diff changes, and the subset whose added or deleted text is
    neither blank nor a % comment. A deletion is placed at the new-file line
    where the deleted text used to be."""
    changed, significant, f, new = {}, {}, None, 0
    for line in text.split("\n"):
        if line.startswith("+++ "):
            f = line[4:].split("\t")[0].strip()
            f = f[2:] if f.startswith("b/") else f
            changed.setdefault(f, set())
            significant.setdefault(f, set())
            continue
        if line.startswith("--- "):
            continue
        m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if m:
            new = int(m.group(1))
            continue
        if f is None:
            continue
        if line.startswith("+"):
            changed[f].add(new)
            if _significant(line[1:]):
                significant[f].add(new)
            new += 1
        elif line.startswith("-"):
            n = max(new, 1)
            changed[f].add(n)
            if _significant(line[1:]):
                significant[f].add(n)
        elif line.startswith(" ") or line == "":
            new += 1
    return changed, significant


def loc_lines(loc):
    if not isinstance(loc, dict) or "file" not in loc:
        return None
    if isinstance(loc.get("lines"), list) and len(loc["lines"]) == 2:
        a, b = loc["lines"]
    elif isinstance(loc.get("line"), int):
        a = b = loc["line"]
    else:
        return None
    return loc["file"], a, b


def loc_text(loc):
    f, a, b = loc_lines(loc)
    return f"{f}, line {a}" if a == b else f"{f}, lines {a}-{b}"


def assess(point, d, changed):
    """Return (state, response lines, open-item reason or None, diff status)."""
    pid = point["id"]
    asks_refs = bool(REFERENCE_REQUEST.search(point["text"]))
    if not d:
        msg = f"no decision is recorded for {pid}. Give a decision and the response."
        if asks_refs:
            msg += (" The reviewer asks for references; this Skill suggests none. List the "
                    "works you choose to cite, if any.")
        return "no decision", [PLACEHOLDER.format(msg)], "no decision", "-"
    status = d.get("status")
    if not status:
        return "no decision", [PLACEHOLDER.format(
            f"no decision is recorded for {pid} (status is empty). Give a decision and "
            "the response.")], "no decision", "-"
    if status in ("done", "partial"):
        what = (d.get("what") or "").strip()
        loc = loc_lines(d.get("location"))
        if not what or not loc:
            return ("incomplete", [PLACEHOLDER.format(
                f"the change log marks {pid} as {status} but gives no "
                f"{'description' if not what else 'location (file and lines)'}.")],
                "incomplete entry", "-")
        if d.get("confirmed") is not True:
            return ("not confirmed", [PLACEHOLDER.format(
                f"the change log lists this change as {status} but not confirmed. Confirm "
                f"that it was made: \"{what}\"")], "not confirmed", "-")
        diff_status = "not checked (no diff)"
        if changed is not None:
            f, a, b = loc
            if any(n in changed.get(f, set()) for n in range(a, b + 1)):
                diff_status = "in diff"
            else:
                return ("not in diff", [PLACEHOLDER.format(
                    f"the change log says this was done at {loc_text(d['location'])}, but the "
                    f"diff changes none of those lines. Check the change and its location: "
                    f"\"{what}\"")], "location not in diff", "NOT in diff")
        lines = [what, "", f"*Location:* {loc_text(d['location'])}."]
        unverified = changed is None
        if unverified:
            lines = [PLACEHOLDER.format(UNVERIFIED), ""] + lines
        if status == "partial":
            nd = (d.get("not_done") or "").strip()
            lines += ["", "*Not changed:* " + (nd if nd else PLACEHOLDER.format(
                "say what was not changed and why."))]
            reasons = ([UNVERIFIED_OPEN] if unverified else []) + \
                ([] if nd else ["partial without reason"])
            return ("partly made", lines, "; ".join(reasons) or None, diff_status)
        return "made", lines, UNVERIFIED_OPEN if unverified else None, diff_status
    if status == "declined":
        reason = (d.get("reason") or "").strip()
        if not reason:
            return "declined", [PLACEHOLDER.format("give the reason for declining.")], \
                "decline without reason", "-"
        return "declined", [reason], None, "-"
    if status == "noted":
        reply = (d.get("reply") or "").strip()
        if not reply:
            return "noted", [PLACEHOLDER.format("give the reply.")], "noted without reply", "-"
        return "noted", [reply], None, "-"
    if status == "planned":
        what = (d.get("what") or "").strip().rstrip(".")
        return ("planned", [PLACEHOLDER.format(
            f"the change log lists this change as planned, not made: \"{what}\". Make the "
            f"change and mark it done and confirmed, or decline it with a reason.")],
            "planned, not made", "-")
    return ("unknown status", [PLACEHOLDER.format(
        f"unknown status '{status}' in the change log for {pid}.")], "unknown status", "-")


def build(reviews_path: str, changes: dict, diff_text: str | None = None) -> dict:
    with open(reviews_path, encoding="utf-8") as fh:
        split = split_points.split(fh.read(), os.path.basename(reviews_path))
    decisions = changes.get("decisions", {})
    changed, significant = parse_diff(diff_text) if diff_text is not None else (None, {})
    rows = []
    for p in split["points"]:
        state, lines, open_reason, diff_status = assess(p, decisions.get(p["id"]), changed)
        rows.append({"id": p["id"], "reviewer": p["reviewer"], "point": p["text"],
                     "state": state, "open": open_reason, "diff": diff_status,
                     "location": (loc_text(decisions[p["id"]]["location"])
                                  if p["id"] in decisions and loc_lines(decisions[p["id"]].get("location"))
                                  else "-"),
                     "response": lines})
    point_ids = {p["id"] for p in split["points"]}
    unknown = sorted(set(decisions) - point_ids)
    claimed = [loc_lines(d.get("location")) for d in decisions.values() if loc_lines(d.get("location"))]
    unmentioned = []
    for f, lines in sorted(significant.items()):
        left = {n for n in lines if not any(c[0] == f and c[1] <= n <= c[2] for c in claimed)}
        unmentioned += [(f, a, b) for a, b in _runs(left)]
    return {"points": split, "rows": rows, "unknown_ids": unknown,
            "preamble_text": split_points.preamble_warning(split, _read(reviews_path)),
            "unmentioned_hunks": [{"file": f, "lines": [a, b]} for f, a, b in unmentioned],
            "diff_given": diff_text is not None}


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def unverified_ids(result: dict) -> list:
    return [r["id"] for r in result["rows"] if UNVERIFIED_OPEN in (r["open"] or "")]


def render_letter(result: dict) -> str:
    out = ["# Response to reviewers", ""]
    unverified = unverified_ids(result)
    if unverified:
        out += ["> **UNVERIFIED DRAFT - NOT READY TO SEND.** " + PLACEHOLDER.format(
            "no diff was given, so the changes this letter describes as made ("
            + ", ".join(unverified) + ") were not checked against the revised manuscript. "
            "Each is marked UNVERIFIED below. Build again with --diff before you copy any "
            "of this text into a real response."), ""]
    out += [OPENING, ""]
    reviewer = None
    for r in result["rows"]:
        if r["reviewer"] != reviewer:
            reviewer = r["reviewer"]
            out += [f"## {split_points.label(reviewer)}", ""]
        out += [f"### {r['id']}", "", f"> {r['point']}", "", "**Response.**", ""]
        out += r["response"] + [""]
    return "\n".join(out)


def render_matrix(result: dict) -> str:
    out = ["# Response matrix", "",
           "| Point | Reviewer comment (start) | State | Location (revised) | Diff | Open item |",
           "|---|---|---|---|---|---|"]
    for r in result["rows"]:
        start = " ".join(r["point"].split()[:12]) + (" ..." if len(r["point"].split()) > 12 else "")
        out.append(f"| {r['id']} | {start.replace('|', '/')} | {r['state']} | {r['location']} | "
                   f"{r['diff']} | {r['open'] or '-'} |")
    return "\n".join(out) + "\n"


def consistency(result: dict) -> dict:
    open_items = [{"id": r["id"], "reason": r["open"]} for r in result["rows"] if r["open"]]
    return {"points": len(result["rows"]),
            "states": {s: sum(1 for r in result["rows"] if r["state"] == s)
                       for s in sorted({r["state"] for r in result["rows"]})},
            "open_items": open_items,
            "change_log_ids_not_in_reviews": result["unknown_ids"],
            "diff_given": result["diff_given"],
            "diff_changes_not_mentioned": result["unmentioned_hunks"],
            "uncovered_review_lines": result["points"]["uncovered_lines"],
            "preamble_lines": result["points"].get("preamble_lines", []),
            "unverified_claims": unverified_ids(result)}


def render_consistency(c: dict) -> str:
    out = ["# Consistency report", "",
           f"- Points: {c['points']} ("
           + ", ".join(f"{n} {s}" for s, n in c["states"].items()) + ")",
           f"- Open items in the letter: {len(c['open_items'])}"
           + (" (the letter is NOT ready to send)" if c["open_items"] else ""), ""]
    if c["open_items"]:
        out += ["## Open items", ""] + [f"- {o['id']}: {o['reason']}" for o in c["open_items"]] + [""]
    out += ["## Diff", ""]
    if not c["diff_given"]:
        out += ["No diff given; claimed changes were not checked against the manuscript."
                + (" UNVERIFIED in the letter: " + ", ".join(c["unverified_claims"])
                   + ". Build again with --diff." if c.get("unverified_claims") else ""), ""]
    elif c["diff_changes_not_mentioned"]:
        out += ["Changes in the diff that no change-log entry mentions (tell the reviewers, or "
                "check that they are intended). Blank lines and % comment lines are not "
                "counted:", ""]
        out += [f"- {h['file']}, lines {h['lines'][0]}-{h['lines'][1]}"
                for h in c["diff_changes_not_mentioned"]] + [""]
    else:
        out += ["Every change in the diff is covered by a change-log entry (blank lines "
                "and % comment lines are not counted).", ""]
    if c["change_log_ids_not_in_reviews"]:
        out += ["## Change-log entries for points that do not exist", ""]
        out += [f"- {i}" for i in c["change_log_ids_not_in_reviews"]] + [""]
    if c["uncovered_review_lines"]:
        out += ["## Review text not assigned to any point", "",
                f"- lines {c['uncovered_review_lines']}", ""]
    if c.get("preamble_lines"):
        pl = c["preamble_lines"]
        out += ["## Text before the first heading (not answered)", "",
                f"- lines {pl[0]}-{pl[-1]} ({len(pl)} non-blank). If this is the editor's or "
                "associate editor's text, put a line \"Editor\" or \"Associate Editor\" above "
                "it and build again.", ""]
    return "\n".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Build a response matrix and letter draft.")
    p.add_argument("reviews")
    p.add_argument("changes")
    p.add_argument("--out", required=True)
    p.add_argument("--diff")
    args = p.parse_args(argv)
    try:
        with open(args.changes, encoding="utf-8") as fh:
            changes = json.load(fh)
        diff = None
        if args.diff:
            with open(args.diff, encoding="utf-8") as fh:
                diff = fh.read()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    inputs = {os.path.dirname(os.path.abspath(x)) for x in (args.reviews, args.changes)}
    if os.path.abspath(args.out) in inputs:
        print("error: write the outputs to a separate folder, not next to the inputs",
              file=sys.stderr)
        return 2
    result = build(args.reviews, changes, diff)
    os.makedirs(args.out, exist_ok=True)
    c = consistency(result)
    files = {"points.json": json.dumps(result["points"], indent=2) + "\n",
             "matrix.md": render_matrix(result),
             "letter.md": render_letter(result),
             "consistency.json": json.dumps(c, indent=2) + "\n",
             "consistency.md": render_consistency(c)}
    for name, text in files.items():
        with open(os.path.join(args.out, name), "w", encoding="utf-8") as fh:
            fh.write(text)
    print(render_consistency(c))
    if result.get("preamble_text"):
        print(result["preamble_text"], file=sys.stderr)
    print(summary_line(c, args.out), file=sys.stderr)
    return 3 if c["open_items"] else 0


def summary_line(c: dict, out_dir: str) -> str:
    n = len(c["open_items"])
    line = (f"Build complete: {c['points']} points, {n} open item(s)"
            + (f" ({len(c['unverified_claims'])} UNVERIFIED: no diff)"
               if c.get("unverified_claims") else "")
            + f". Letter, matrix and consistency report written to {out_dir}.")
    if n:
        line += " Exit code 3 = letter written but NOT ready to send (see consistency.md)."
    return line


if __name__ == "__main__":
    sys.exit(main())
