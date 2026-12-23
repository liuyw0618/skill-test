#!/usr/bin/env python3
"""Check a LaTeX project for reference, numbering and notation consistency.

Read-only: this script never writes to the project. Standard library only.

Usage:
    python3 check_latex.py path/to/main.tex [--json report.json] [--md report.md]
                                            [--no-notation]

Deterministic rules (the same input always gives the same findings):
  undefined-label       \\ref-like command to a label that is never defined (error)
  duplicate-label       the same label defined more than once (error)
  unused-label          label defined but never referenced (info)
  hard-coded-reference  "Theorem 3", "Eq. (2)", "Section 4" typed as text (warning)
  mixed-equation-refs   equations referenced with both \\eqref and \\ref (warning)
  theorem-counter-shared  theorem-class environments split across counters (warning)
  theorem-counter-within  theorem-class environments reset by different units (warning)
  missing-input         \\input/\\include/\\subfile target not found (warning)
  undefined-citation    \\cite-like key with no bibliography entry (error)
  citation-key-case     cited key matches an entry only if letter case is
                        ignored; BibTeX accepts it, Biber does not (warning)
  citation-key-space    a key followed by a space inside \\cite{...}; LaTeX keeps
                        the space, so the citation is undefined (error)
  duplicate-bib-entry   the same key defined twice in the .bib files or
                        \\bibitem list, including keys that differ only in
                        letter case, which BibTeX reports as repeated (error)
  unused-bib-entry      bibliography entry never cited (info)
  missing-bibliography  a .bib file named by \\bibliography/\\addbibresource is
                        not found, or citations exist with no bibliography (warning)

Judgement rules (heuristic candidates for a person to confirm; never proof
of an error, and never a statement about mathematical correctness):
  notation-redefined         one symbol given two different meanings
  notation-table-conflict    notation table and text give a symbol different meanings
  notation-variant           two macros for what may be one symbol (\\epsilon/\\varepsilon)
  notation-used-before-defined  symbol appears in mathematics before its definition

Comments, verbatim-like environments and \\verb are ignored. If an included
file is missing, undefined-label, unused-label, undefined-citation and
unused-bib-entry findings are suppressed, because the missing file may define
or use those labels and keys. If a .bib file is missing, undefined-citation
findings are suppressed for the same reason.

Citation keys come from \\cite, \\citep, \\citet, \\parencite, \\textcite,
\\autocite, \\footcite, \\nocite and their relatives (see CITE_COMMANDS).
\\nocite{*} marks every entry as used. Bibliography entries come from the
.bib files named by \\bibliography{a,b} or \\addbibresource{a.bib}, and from
\\bibitem in a thebibliography environment. In .bib files, @string,
@preamble and @comment are not entries, and lines whose first non-blank
character is % are skipped (Biber's rule; BibTeX itself would still read an
entry there).

A one-line summary goes to stderr in every case: the number of findings by
severity, deterministic and judgement, and where the reports were written.

Exit codes: 0 = no findings; 1 = findings; 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, OrderedDict, defaultdict

__version__ = "0.2.0"

VERBATIM_ENVS = {"verbatim", "verbatim*", "Verbatim", "Verbatim*", "lstlisting",
                 "minted", "comment", "BVerbatim", "LVerbatim"}
EQUATION_ENVS = {"equation", "equation*", "align", "align*", "gather", "gather*",
                 "multline", "multline*", "eqnarray", "eqnarray*", "flalign", "flalign*",
                 "alignat", "alignat*", "subequations"}
MATH_ENVS = EQUATION_ENVS | {"displaymath", "math"}
THEOREM_CLASS = {"theorem", "lemma", "proposition", "corollary", "conjecture", "claim",
                 "fact", "hypothesis"}
REF_COMMANDS = {"ref", "eqref", "pageref", "autoref", "cref", "Cref", "vref", "Vref",
                "nameref", "labelcref", "cpageref", "Cpageref", "crefrange", "Crefrange"}
HARD_CODED_WORDS = ["Theorem", "Lemma", "Proposition", "Corollary", "Definition", "Remark",
                    "Example", "Conjecture", "Claim", "Assumption", "Section", "Sec.",
                    "Chapter", "Appendix", "Figure", "Fig.", "Table", "Tab.", "Equation",
                    "Eq.", "Eqs."]
VARIANT_PAIRS = [("\\epsilon", "\\varepsilon"), ("\\phi", "\\varphi"),
                 ("\\theta", "\\vartheta"), ("\\rho", "\\varrho"), ("\\sigma", "\\varsigma"),
                 ("\\pi", "\\varpi")]
BOLD_MACROS = ["\\mathbf", "\\boldsymbol", "\\bm", "\\vec"]
CITE_COMMANDS = {"cite", "Cite", "citep", "Citep", "citet", "Citet", "citealp", "Citealp",
                 "citealt", "Citealt", "citeauthor", "Citeauthor", "citeyear", "citeyearpar",
                 "citenum", "parencite", "Parencite", "textcite", "Textcite", "autocite",
                 "Autocite", "footcite", "footcitetext", "smartcite", "Smartcite",
                 "supercite", "fullcite", "nocite"}
NOT_BIB_ENTRIES = {"string", "preamble", "comment"}
SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


class Finding(dict):
    def __init__(self, rule, kind, severity, file, line, message, related=None):
        super().__init__(rule=rule, kind=kind, severity=severity, file=file, line=line,
                         message=message, related=related or [])


# --------------------------------------------------------------------------
# Reading the project
# --------------------------------------------------------------------------

def _strip_comment(line: str) -> str:
    i = 0
    while True:
        j = line.find("%", i)
        if j < 0:
            return line
        k, n = j - 1, 0
        while k >= 0 and line[k] == "\\":
            n += 1
            k -= 1
        if n % 2 == 0:
            return line[:j]
        i = j + 1


def _blank_verb(line: str) -> str:
    out, i = [], 0
    for m in re.finditer(r"\\verb\*?(.)", line):
        if m.start() < i:
            continue
        end = line.find(m.group(1), m.end())
        if end < 0:
            end = len(line) - 1
        out.append(line[i:m.end()])
        out.append(" " * (end - m.end()))
        i = end
    out.append(line[i:])
    return "".join(out)


def clean_lines(text: str) -> list[str]:
    """Remove comments, \\verb arguments and verbatim-like environments,
    keeping one output line per input line so line numbers stay correct."""
    out, in_verb = [], None
    for raw in text.split("\n"):
        line = raw.rstrip("\r")
        if in_verb:
            end = f"\\end{{{in_verb}}}"
            k = line.find(end)
            if k < 0:
                out.append("")
                continue
            line = " " * (k + len(end)) + line[k + len(end):]
            in_verb = None
        line = _strip_comment(_blank_verb(line))
        m = re.search(r"\\begin\{(" + "|".join(re.escape(e) for e in VERBATIM_ENVS) + r")\}",
                      line)
        if m:
            env = m.group(1)
            end = f"\\end{{{env}}}"
            k = line.find(end, m.end())
            if k >= 0:
                line = line[:m.end()] + " " * (k - m.end()) + line[k:]
            else:
                line = line[:m.end()]
                in_verb = env
        out.append(line)
    return out


class Project:
    """The include tree in document order, with comments and verbatim removed."""

    def __init__(self, main: str):
        self.main = os.path.abspath(main)
        self.root = os.path.dirname(self.main)
        self.lines = []       # (relfile, lineno, cleaned text) in document order
        self.files = []       # relfiles in first-visit order
        self.missing = []     # (relfile, lineno, target)
        self._visit(self.main, set())

    def rel(self, path: str) -> str:
        return os.path.relpath(path, self.root).replace(os.sep, "/")

    def _resolve(self, target: str) -> str | None:
        cand = os.path.join(self.root, target)
        for c in (cand, cand + ".tex"):
            if os.path.isfile(c):
                return c
        return None

    def _visit(self, path: str, stack: set):
        rel = self.rel(path)
        if path in stack:
            return
        if rel not in self.files:
            self.files.append(rel)
        with open(path, encoding="utf-8", errors="replace") as fh:
            cleaned = clean_lines(fh.read())
        for n, line in enumerate(cleaned, 1):
            pieces = list(re.finditer(r"\\(input|include|subfile)\s*\{([^}]+)\}", line))
            if not pieces:
                self.lines.append((rel, n, line))
                continue
            pos = 0
            for m in pieces:
                self.lines.append((rel, n, line[pos:m.start()] + " " * (m.end() - m.start())))
                target = m.group(2).strip()
                found = self._resolve(target)
                if found:
                    self._visit(found, stack | {path})
                elif not _is_system_file(target):
                    self.missing.append((rel, n, target))
                pos = m.end()
            self.lines.append((rel, n, " " * pos + line[pos:]))


def _is_system_file(target: str) -> bool:
    if not shutil.which("kpsewhich"):
        return False
    name = target if os.path.splitext(target)[1] else target + ".tex"
    try:
        r = subprocess.run(["kpsewhich", name], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return False
    return bool(r.stdout.strip())


# --------------------------------------------------------------------------
# Extraction
# --------------------------------------------------------------------------

def scan(project: Project) -> dict:
    labels = defaultdict(list)       # key -> [(file, line, kind)]
    refs = []                        # (cmd, key, file, line, style)
    theorems = OrderedDict()         # env -> dict
    env_stack = []
    token = re.compile(r"\\(begin|end)\s*\{([^}]+)\}|\\label\s*\{([^}]+)\}|"
                       r"\\(" + "|".join(sorted(REF_COMMANDS, key=len, reverse=True)) +
                       r")\*?\s*\{([^}]+)\}|\\newtheorem(\*?)\s*\{([^}]+)\}\s*"
                       r"(?:\[([^\]]*)\])?\s*\{([^}]*)\}\s*(?:\[([^\]]*)\])?")
    for f, n, line in project.lines:
        for m in token.finditer(line):
            if m.group(1) == "begin":
                env_stack.append(m.group(2).strip())
            elif m.group(1) == "end":
                env = m.group(2).strip()
                if env in env_stack:
                    while env_stack and env_stack.pop() != env:
                        pass
            elif m.group(3):
                kind = "other"
                for env in reversed(env_stack):
                    if env in EQUATION_ENVS:
                        kind = "equation"
                        break
                    if env in theorems:
                        kind = "theorem:" + env
                        break
                    if env in ("figure", "figure*", "table", "table*"):
                        kind = env.rstrip("*")
                        break
                labels[m.group(3).strip()].append((f, n, kind))
            elif m.group(4):
                cmd = m.group(4)
                before = line[:m.start()].rstrip()
                style = cmd
                if cmd == "ref" and before.endswith("("):
                    style = "paren-ref"
                for key in m.group(5).split(","):
                    if key.strip():
                        refs.append((cmd, key.strip(), f, n, style))
            elif m.group(7) is not None:
                env = m.group(7).strip()
                theorems[env] = {"starred": m.group(6) == "*", "shared": (m.group(8) or "").strip() or None,
                                 "title": m.group(9).strip(), "within": (m.group(10) or "").strip() or None,
                                 "file": f, "line": n}
    return {"labels": labels, "refs": refs, "theorems": theorems}


# --------------------------------------------------------------------------
# Deterministic rules
# --------------------------------------------------------------------------

def rule_labels(project, data) -> list:
    out = []
    labels, refs = data["labels"], data["refs"]
    suppressed = bool(project.missing)
    for key, defs in labels.items():
        first = defs[0]
        for d in defs[1:]:
            out.append(Finding("duplicate-label", "deterministic", "error", d[0], d[1],
                               f"label '{key}' is defined more than once; first definition "
                               f"at {first[0]}:{first[1]}",
                               [{"file": first[0], "line": first[1]}]))
    if not suppressed:
        for cmd, key, f, n, _ in refs:
            if key not in labels:
                out.append(Finding("undefined-label", "deterministic", "error", f, n,
                                   f"\\{cmd}{{{key}}} refers to a label that is not defined"))
        referenced = {r[1] for r in refs}
        for key, defs in labels.items():
            if key not in referenced:
                out.append(Finding("unused-label", "deterministic", "info", defs[0][0], defs[0][1],
                                   f"label '{key}' is never referenced"))
    for f, n, target in project.missing:
        unresolved = sorted({r[1] for r in refs if r[1] not in labels})
        msg = f"included file '{target}' was not found; undefined-label, unused-label, " \
              f"undefined-citation and unused-bib-entry checks are suppressed because it " \
              f"may define or use labels and citations"
        if unresolved:
            msg += f" (references not resolved in the files read: {', '.join(unresolved)})"
        out.append(Finding("missing-input", "deterministic", "warning", f, n, msg))
    return out


def rule_hard_coded(project, data) -> list:
    words = set(HARD_CODED_WORDS) | {t["title"] for t in data["theorems"].values() if t["title"]}
    alt = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    pat = re.compile(r"(?<![\\A-Za-z])(" + alt + r")s?(?:~|\s)+\(?(\d+(?:\.\d+)*)\)?")
    out = []
    for f, n, line in project.lines:
        # Text inside \cite[...] refers to other works, not to this document.
        scrubbed = re.sub(r"\\cite[a-zA-Z]*\s*\[[^\]]*\]", lambda m: " " * len(m.group(0)), line)
        for m in pat.finditer(scrubbed):
            after = scrubbed[m.end():m.end() + 30]
            if re.match(r"\s*(of|in|from)\s*(\\cite|\[|~\\cite)", after) or \
                    re.match(r"\s*~?\\cite", after):
                continue
            out.append(Finding("hard-coded-reference", "deterministic", "warning", f, n,
                               f"'{m.group(0).strip()}' is typed as text; use \\ref/\\eqref "
                               f"(or \\cref) so the number follows the document"))
    return out


def rule_mixed_eqrefs(data) -> list:
    eq_labels = {k for k, d in data["labels"].items() if any(x[2] == "equation" for x in d)}
    uses = [r for r in data["refs"] if r[1] in eq_labels and r[0] in ("ref", "eqref")]
    styles = Counter("eqref" if r[4] in ("eqref", "paren-ref") else "ref" for r in uses)
    if len(styles) < 2:
        return []
    majority = "eqref" if styles["eqref"] >= styles["ref"] else "ref"
    out = []
    for cmd, key, f, n, style in uses:
        s = "eqref" if style in ("eqref", "paren-ref") else "ref"
        if s != majority:
            out.append(Finding("mixed-equation-refs", "deterministic", "warning", f, n,
                               f"equation '{key}' is referenced with \\{cmd}; the document "
                               f"otherwise uses \\{majority} for equations "
                               f"({styles[majority]} of {sum(styles.values())} references)"))
    return out


def rule_theorem_counters(data) -> list:
    thms = {k: v for k, v in data["theorems"].items() if not v["starred"]}

    def root(env, seen=()):
        sh = thms.get(env, {}).get("shared")
        if sh and sh in thms and sh not in seen:
            return root(sh, seen + (env,))
        return sh or env

    def within(env):
        r = root(env)
        return thms[r]["within"] if r in thms else None

    cls = [e for e, v in thms.items() if e.lower() in THEOREM_CLASS or
           v["title"].lower() in THEOREM_CLASS]
    out = []
    if len(cls) < 2:
        return out
    groups = defaultdict(list)
    for e in cls:
        groups[root(e)].append(e)
    if len(groups) > 1:
        main = max(groups, key=lambda g: (len(groups[g]), "theorem" in groups[g],
                                          -cls.index(groups[g][0])))
        for g, members in groups.items():
            if g == main:
                continue
            for e in members:
                t = thms[e]
                out.append(Finding(
                    "theorem-counter-shared", "deterministic", "warning", t["file"], t["line"],
                    f"'{e}' is numbered with counter '{g}' while {', '.join(groups[main])} "
                    f"share counter '{main}'; a {t['title']} can then carry the same "
                    f"number as an earlier statement of another kind",
                    [{"file": thms[x]["file"], "line": thms[x]["line"]} for x in groups[main]]))
    units = Counter(within(e) for e in cls)
    if len(units) > 1:
        common = units.most_common(1)[0][0]
        for e in cls:
            if within(e) != common:
                t = thms[e]
                out.append(Finding(
                    "theorem-counter-within", "deterministic", "warning", t["file"], t["line"],
                    f"'{e}' is numbered {('within ' + within(e)) if within(e) else 'without a parent counter'} "
                    f"while most theorem-class environments are numbered "
                    f"{('within ' + common) if common else 'without a parent counter'}"))
    return out


# --------------------------------------------------------------------------
# Citations (deterministic)
# --------------------------------------------------------------------------

CITE_RE = re.compile(r"\\(" + "|".join(sorted(CITE_COMMANDS, key=len, reverse=True)) +
                     r")\*?((?:\s*\[[^\]]*\]){0,2})\s*\{([^}]*)\}")
BIBRES_RE = re.compile(r"\\(bibliography|addbibresource)\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}")
BIBITEM_RE = re.compile(r"\\bibitem\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}")


def parse_bib(text: str) -> list[tuple[str, int]]:
    """Return (key, line) for each entry. Only an '@' outside every entry starts
    an entry, so an '@' inside a field (an e-mail address, say) is not one."""
    line_starts = [0] + [m.end() for m in re.finditer("\n", text)]
    skipped = {i + 1 for i, ln in enumerate(text.split("\n")) if ln.lstrip().startswith("%")}
    head = re.compile(r"@\s*([A-Za-z]+)\s*([{(])\s*([^,\s{}()]*)")
    out, i, n = [], 0, len(text)
    while True:
        j = text.find("@", i)
        if j < 0:
            return out
        line = bisect.bisect_right(line_starts, j)
        m = head.match(text, j)
        if not m or line in skipped:
            i = j + 1
            continue
        if m.group(1).lower() not in NOT_BIB_ENTRIES and m.group(3):
            out.append((m.group(3), line))
        opener, k, depth = m.group(2), m.end(2), 0
        while k < n:
            ch = text[k]
            if ch == "{":
                depth += 1
            elif ch == "}":
                if depth == 0 and opener == "{":
                    break
                depth -= 1
            elif ch == ")" and opener == "(" and depth == 0:
                break
            k += 1
        i = k + 1


def scan_citations(project: Project) -> dict:
    cites, items, resources = [], [], []   # cites: (cmd, key, file, line)
    spaced = []                             # (cmd, [keys], file, line)
    for f, n, line in project.lines:
        for m in CITE_RE.finditer(line):
            bad = []
            for raw in m.group(3).split(","):
                if raw.strip():
                    cites.append((m.group(1), raw.strip(), f, n))
                    if raw != raw.rstrip():
                        bad.append(raw.strip())
            if bad:
                spaced.append((m.group(1), bad, f, n))
        for m in BIBRES_RE.finditer(line):
            for name in m.group(2).split(","):
                if name.strip():
                    resources.append((m.group(1), name.strip(), f, n))
        for m in BIBITEM_RE.finditer(line):
            items.append((m.group(1).strip(), f, n))
    entries = [(key, f, n) for key, f, n in items]
    missing_bib = []
    for cmd, name, f, n in resources:
        target = name if name.lower().endswith(".bib") else name + ".bib"
        path = os.path.join(project.root, target)
        if not os.path.isfile(path):
            if not _is_system_file(target):
                missing_bib.append((name, f, n))
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            for key, line in parse_bib(fh.read()):
                entries.append((key, project.rel(path), line))
    return {"cites": cites, "entries": entries, "resources": resources,
            "missing_bib": missing_bib, "has_bibitems": bool(items), "spaced": spaced}


def rule_citations(project, cdata) -> list:
    out = []
    cites, entries = cdata["cites"], cdata["entries"]
    by_key, first_fold, duplicated = {}, {}, set()
    for key, f, n in entries:
        fold = key.lower()
        if fold in first_fold:
            duplicated.add(fold)
            k0, f0, n0 = first_fold[fold]
            same = k0 == key
            out.append(Finding(
                "duplicate-bib-entry", "deterministic", "error", f, n,
                (f"bibliography key '{key}' is defined more than once; first entry at {f0}:{n0}"
                 if same else
                 f"bibliography key '{key}' differs only in letter case from '{k0}' at "
                 f"{f0}:{n0}; BibTeX reports this as a repeated entry (Biber treats them "
                 f"as different keys)"),
                [{"file": f0, "line": n0}]))
        else:
            first_fold[fold] = (key, f, n)
        by_key.setdefault(key, (f, n))
    has_source = bool(cdata["resources"]) or cdata["has_bibitems"]
    real_cites = [c for c in cites if c[1] != "*"]
    if real_cites and not has_source:
        c = real_cites[0]
        out.append(Finding("missing-bibliography", "deterministic", "warning", c[2], c[3],
                           "citations are used but no bibliography was found (no "
                           "\\bibliography, \\addbibresource or thebibliography); citation "
                           "keys were not checked"))
        return out
    for cmd, keys, f, n in cdata["spaced"]:
        out.append(Finding("citation-key-space", "deterministic", "error", f, n,
                           f"\\{cmd}{{...}}: key{'s' if len(keys) > 1 else ''} "
                           f"{', '.join(repr(k) for k in keys)} "
                           f"{'are' if len(keys) > 1 else 'is'} followed by a space; LaTeX "
                           f"keeps the space as part of the key, so the citation is undefined "
                           f"(BibTeX: 'White space in argument')"))
    for name, f, n in cdata["missing_bib"]:
        out.append(Finding("missing-bibliography", "deterministic", "warning", f, n,
                           f"bibliography file '{name}' was not found; undefined-citation "
                           f"checks are suppressed because it may define the missing keys"))
    if not project.missing and not cdata["missing_bib"]:
        for cmd, key, f, n in real_cites:
            if key in by_key:
                continue
            near = [k for k in by_key if k.lower() == key.lower()]
            if near:
                out.append(Finding("citation-key-case", "deterministic", "warning", f, n,
                                   f"\\{cmd}{{{key}}} matches the entry '{near[0]}' only if "
                                   f"letter case is ignored; BibTeX accepts this, Biber reports "
                                   f"the citation as undefined"))
            else:
                out.append(Finding("undefined-citation", "deterministic", "error", f, n,
                                   f"\\{cmd}{{{key}}} cites a key with no bibliography entry"))
    if not project.missing and not any(c[1] == "*" for c in cites):
        # Case-insensitive, so that a key cited with the wrong case (already
        # reported as undefined) does not also make its entry look unused.
        cited = {c[1].lower() for c in real_cites}
        for key, (f, n) in by_key.items():
            if key.lower() not in cited and key.lower() not in duplicated:
                out.append(Finding("unused-bib-entry", "deterministic", "info", f, n,
                                   f"bibliography entry '{key}' is never cited"))
    return out


# --------------------------------------------------------------------------
# Notation (judgement)
# --------------------------------------------------------------------------

SYMBOL = r"(?:\\(?:mathbf|boldsymbol|bm|vec|hat|tilde|bar|mathcal|mathrm)\{\\?[A-Za-z]+\}|\\[A-Za-z]+|[A-Za-z])(?:_\{?[A-Za-z0-9]+\}?)?"
STOP = {"the", "a", "an", "of", "and", "in", "on", "at", "for", "to", "is", "be", "by", "its"}
DEF_PATTERNS = [
    re.compile(r"\b[Ll]et\s+\$(" + SYMBOL + r")\$\s+(?:denote|be|represent)s?\s+([^$.,;:]+)"),
    re.compile(r"\$(" + SYMBOL + r")\$\s+(?:denotes|stands for|represents|is the|is a|is an)\s+([^$.,;:]+)"),
    re.compile(r"\b[Ww]e\s+denote\s+([^$.,;:]+?)\s+by\s+\$(" + SYMBOL + r")\$", ),
]
TABLE_ROW = re.compile(r"^\s*\$(" + SYMBOL + r")\$\s*&\s*([^$&\\]+?)\s*(?:\\\\|$)")


def _meaning_text(text: str) -> str:
    """Cut a definition phrase at the first conjunction: 'the speed and ...'."""
    return re.split(r"\s+(?:and|or|which|that|while|whereas)(?:\s+|$)", text.strip())[0]


def _meaning_words(text: str) -> list[str]:
    words = re.findall(r"[a-z]+", text.lower())
    return [w for w in words if w not in STOP][:6]


def _math_spans(text: str) -> list[tuple[int, int]]:
    spans, i, n = [], 0, len(text)
    env_re = re.compile(r"\\begin\{(" + "|".join(re.escape(e) for e in MATH_ENVS) + r")\}")
    while i < n:
        c = text[i]
        if c == "\\" and i + 1 < n:
            nxt = text[i + 1]
            if nxt in "([":
                close = "\\)" if nxt == "(" else "\\]"
                j = text.find(close, i + 2)
                j = n if j < 0 else j
                spans.append((i + 2, j))
                i = j + 2
                continue
            m = env_re.match(text, i)
            if m:
                end = f"\\end{{{m.group(1)}}}"
                j = text.find(end, m.end())
                j = n if j < 0 else j
                spans.append((m.end(), j))
                i = j + len(end)
                continue
            i += 2
            continue
        if c == "$":
            double = text.startswith("$$", i)
            d = 2 if double else 1
            j = i + d
            while True:
                j = text.find("$$" if double else "$", j)
                if j < 0 or text[j - 1] != "\\":
                    break
                j += 1
            j = n if j < 0 else j
            spans.append((i + d, j))
            i = j + d
            continue
        i += 1
    return spans


def rule_notation(project) -> list:
    text_parts, offsets = [], []
    pos = 0
    for f, n, line in project.lines:
        offsets.append((pos, f, n))
        text_parts.append(line)
        pos += len(line) + 1
    text = "\n".join(text_parts)
    starts = [o[0] for o in offsets]

    def index(off):
        return bisect.bisect_right(starts, off) - 1

    def where(off):
        k = index(off)
        return offsets[k][1], offsets[k][2]

    def same_paragraph(off_a, off_b):
        """True if no blank line or file change separates the two offsets.
        Covers the usual 'equation ... where $u$ denotes ...' style."""
        ka, kb = sorted((index(off_a), index(off_b)))
        if project.lines[ka][0] != project.lines[kb][0]:
            return False
        return all(project.lines[k][2].strip() for k in range(ka + 1, kb))

    spans = _math_spans(text)
    occurrences = defaultdict(list)  # symbol -> [offset]
    tok = re.compile(r"(?<![A-Za-z\\])(" + SYMBOL + r")(?![A-Za-z])")
    for a, b in spans:
        for m in tok.finditer(text, a, b):
            occurrences[m.group(1)].append(m.start())
            base = re.match(r"\\[A-Za-z]+|[A-Za-z]", m.group(1)).group(0)
            if base != m.group(1):
                occurrences[base].append(m.start())

    defs = defaultdict(list)  # symbol -> [(offset, meaning words, source, raw)]
    for k, (f, n, line) in enumerate(project.lines):
        off = offsets[k][0]
        for p in DEF_PATTERNS:
            for m in p.finditer(line):
                if p is DEF_PATTERNS[2]:
                    sym, meaning = m.group(2), m.group(1)
                    sym_off = off + m.start(2)
                else:
                    sym, meaning = m.group(1), m.group(2)
                    sym_off = off + m.start(1)
                meaning = _meaning_text(meaning)
                words = _meaning_words(meaning)
                if words:
                    defs[sym].append((sym_off, words, "text", meaning))
        m = TABLE_ROW.match(line)
        if m:
            words = _meaning_words(m.group(2))
            if words:
                defs[m.group(1)].append((off + m.start(1), words, "notation table",
                                         m.group(2).strip()))

    out = []
    for sym, ds in defs.items():
        ds = sorted(ds)
        first = ds[0]
        for d in ds[1:]:
            a, b = set(first[1]), set(d[1])
            if len(a & b) / len(a | b) >= 0.5:
                continue
            f1, l1 = where(first[0])
            f2, l2 = where(d[0])
            table = "notation table" in (first[2], d[2])
            out.append(Finding(
                "notation-table-conflict" if table else "notation-redefined", "judgement",
                "warning", f2, l2,
                f"${sym}$ is given two meanings: \"{first[3]}\" ({first[2]}, {f1}:{l1}) and "
                f"\"{d[3]}\" ({d[2]}, {f2}:{l2}); confirm whether both are intended",
                [{"file": f1, "line": l1}]))
            break
        first_def_off = first[0]
        uses = [o for o in occurrences.get(sym, []) if o < first_def_off - 1
                and not same_paragraph(o, first_def_off)]
        if uses:
            fu, lu = where(uses[0])
            fd, ld = where(first_def_off)
            out.append(Finding(
                "notation-used-before-defined", "judgement", "warning", fu, lu,
                f"${sym}$ appears in mathematics at {fu}:{lu} before it is defined at "
                f"{fd}:{ld} (\"{first[3]}\")", [{"file": fd, "line": ld}]))

    def first_use(sym):
        occ = occurrences.get(sym)
        return where(min(occ)) if occ else None

    for a, b in VARIANT_PAIRS:
        ua, ub = first_use(a), first_use(b)
        if ua and ub:
            out.append(Finding(
                "notation-variant", "judgement", "warning", ub[0], ub[1],
                f"both {a} ({ua[0]}:{ua[1]}) and {b} ({ub[0]}:{ub[1]}) are used; confirm "
                f"whether they denote different quantities", [{"file": ua[0], "line": ua[1]}]))
    letters = defaultdict(dict)
    for sym in occurrences:
        m = re.fullmatch(r"(\\mathbf|\\boldsymbol|\\bm|\\vec)\{([A-Za-z])\}", sym)
        if m:
            letters[m.group(2)][m.group(1)] = first_use(sym)
    for letter, styles in letters.items():
        if len(styles) > 1:
            items = sorted(styles.items(), key=lambda kv: (kv[1][0], kv[1][1]))
            (m1, u1), (m2, u2) = items[0], items[1]
            out.append(Finding(
                "notation-variant", "judgement", "warning", u2[0], u2[1],
                f"{m1}{{{letter}}} ({u1[0]}:{u1[1]}) and {m2}{{{letter}}} ({u2[0]}:{u2[1]}) "
                f"are both used; confirm whether they denote the same quantity",
                [{"file": u1[0], "line": u1[1]}]))
    return out


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------

def check(main: str, notation: bool = True) -> dict:
    project = Project(main)
    data = scan(project)
    findings = rule_labels(project, data) + rule_hard_coded(project, data) + \
        rule_mixed_eqrefs(data) + rule_theorem_counters(data) + \
        rule_citations(project, scan_citations(project))
    if notation:
        findings += rule_notation(project)
    order = {f: i for i, f in enumerate(project.files)}
    findings.sort(key=lambda x: (x["kind"] != "deterministic", order.get(x["file"], 99),
                                 x["line"], x["rule"]))
    return {"tool": f"check_latex.py {__version__}", "main": os.path.basename(main),
            "files_read": project.files,
            "missing_inputs": [{"file": f, "line": n, "target": t} for f, n, t in project.missing],
            "findings": findings}


def render_md(report: dict) -> str:
    fs = report["findings"]
    det = [f for f in fs if f["kind"] == "deterministic"]
    jud = [f for f in fs if f["kind"] == "judgement"]
    lines = ["# LaTeX consistency report", "",
             f"- Main file: `{report['main']}`; files read: "
             + ", ".join(f"`{f}`" for f in report["files_read"]),
             f"- Findings: {len(det)} deterministic, {len(jud)} judgement",
             f"- Tool: {report['tool']} (read-only; no file was modified)", ""]
    if report["missing_inputs"]:
        lines.append("- Missing included files: " + ", ".join(
            f"`{m['target']}` ({m['file']}:{m['line']})" for m in report["missing_inputs"]))
        lines.append("")
    for title, group in (("Deterministic findings", det), ("Judgement findings (confirm by reading)", jud)):
        lines += [f"## {title}", ""]
        if not group:
            lines += ["None.", ""]
            continue
        lines += ["| Location | Severity | Rule | Finding |", "|---|---|---|---|"]
        for f in sorted(group, key=lambda x: (SEVERITY_ORDER[x["severity"]],)):
            msg = f["message"].replace("|", "\\|")
            lines.append(f"| `{f['file']}:{f['line']}` | {f['severity']} | {f['rule']} | {msg} |")
        lines.append("")
    lines += ["## Limits", "",
              "- This report checks cross-references, numbering declarations and notation "
              "consistency. It does not check whether any mathematics is correct.",
              "- Judgement findings are heuristic candidates; confirm each by reading both "
              "locations.",
              "- Not checked: labels created by custom macros, \\declaretheorem "
              "(thmtools), multi-key citation commands such as \\cites, whether a cited "
              "work exists or supports the text, and files that could not be found.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Check a LaTeX project (read-only).")
    p.add_argument("main", help="the main .tex file")
    p.add_argument("--json", help="write the JSON report here")
    p.add_argument("--md", help="write the Markdown report here (default: stdout)")
    p.add_argument("--no-notation", action="store_true", help="skip judgement rules")
    args = p.parse_args(argv)
    if not os.path.isfile(args.main):
        print(f"error: {args.main} not found", file=sys.stderr)
        return 2
    report = check(args.main, notation=not args.no_notation)
    md = render_md(report)
    for path in (args.json, args.md):
        if path and os.path.abspath(path).startswith(os.path.dirname(os.path.abspath(args.main)) + os.sep):
            print("error: refusing to write a report inside the project folder", file=sys.stderr)
            return 2
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
            fh.write("\n")
    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(md)
    else:
        sys.stdout.write(md)
    print(summary_line(report, args.md, args.json), file=sys.stderr)
    return 1 if report["findings"] else 0


def summary_line(report: dict, md_path, json_path) -> str:
    fs = report["findings"]
    by_sev = ", ".join(f"{sum(1 for f in fs if f['severity'] == s)} {s}"
                       for s in sorted(SEVERITY_ORDER, key=SEVERITY_ORDER.get)
                       if any(f["severity"] == s for f in fs))
    det = sum(1 for f in fs if f["kind"] == "deterministic")
    where = f"Markdown: {md_path or 'standard output'}" + (f"; JSON: {json_path}" if json_path else "")
    line = (f"Check complete: {len(fs)} finding(s)" + (f" ({by_sev}; {det} deterministic, "
                                                       f"{len(fs) - det} judgement)" if fs else "")
            + f". {where}.")
    if fs:
        line += " Exit code 1 = findings to review (see the report), not a crash."
    return line


if __name__ == "__main__":
    sys.exit(main())
