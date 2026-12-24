"""Apply a user-stated exclusion rule to column data, and log what it removed.

Data points are only ever excluded under a rule the user states in words.
The rule is recorded verbatim, every excluded record is listed in the audit
log, and a caption note is produced so that readers of the figure and table
are told. There is no default rule: with no rule, nothing is excluded.
"""

from __future__ import annotations

import operator

import numpy as np

OPS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le,
       ">": operator.gt, ">=": operator.ge}


def apply_rule(cols: dict, rule: dict | None, id_columns: list[str]):
    """Return (keep_mask, log).

    rule = {"column": "status", "op": "==", "value": "diverged",
            "stated_by": "user", "wording": "Exclude runs whose solver diverged."}
    A row is EXCLUDED when `column op value` is true. For op "nonfinite" the
    row is excluded when the column is NaN or infinite.
    """
    n = len(next(iter(cols.values())))
    if not rule:
        return np.ones(n, dtype=bool), {"rule": None, "excluded": [], "n_excluded": 0}
    if rule.get("stated_by") != "user" or not rule.get("wording"):
        raise ValueError("an exclusion rule must be stated by the user and quoted in "
                         "'wording'; refusing to exclude data otherwise")
    col = np.asarray(cols[rule["column"]])
    if rule["op"] == "nonfinite":
        hit = ~np.isfinite(col.astype(float))
    else:
        value = rule["value"]
        if col.dtype.kind in "fiu":
            value = float(value)
        hit = np.array([OPS[rule["op"]](x, value) for x in col.tolist()], dtype=bool)
    excluded = [{c: (cols[c][i].item() if hasattr(cols[c][i], "item") else cols[c][i])
                 for c in id_columns + [rule["column"]]} for i in np.flatnonzero(hit)]
    log = {"rule": rule, "excluded": excluded, "n_excluded": int(hit.sum()),
           "n_kept": int((~hit).sum())}
    return ~hit, log


_LATEX_SPECIAL = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}",
}


def latex_escape(text: str) -> str:
    """Escape plain text for LaTeX text mode, so that words a user typed
    (e.g. 'error > 1e3 & flag_bad = 1 (5%)') compile and print as typed."""
    return "".join(_LATEX_SPECIAL.get(ch, ch) for ch in str(text))


def caption_note(log: dict, describe_record) -> str:
    """One sentence for the caption, e.g. 'Two runs were excluded ...'.

    The note is LaTeX. The user's rule wording is plain text and is escaped
    here; describe_record must return LaTeX (it may use math, e.g. '$N=4$'),
    so it should escape any free text it inserts with latex_escape()."""
    k = log["n_excluded"]
    if k == 0:
        return ""
    words = {1: "One run was", 2: "Two runs were", 3: "Three runs were"}
    lead = words.get(k, f"{k} runs were")
    items = "; ".join(describe_record(r) for r in log["excluded"])
    wording = latex_escape(log["rule"]["wording"])
    return f"{lead} excluded under the stated rule ``{wording}'': {items}."
