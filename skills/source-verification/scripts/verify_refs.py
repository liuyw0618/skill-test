#!/usr/bin/env python3
"""Verify bibliographic references against public DOI registries.

Reads a BibTeX file (.bib) or a JSON reference list (.json), checks each entry
against doi.org and the Crossref REST API, and writes a Markdown report and an
optional JSON report.

Standard library only. Python 3.8+.

Status values (one per entry):
  VERIFIED       A DOI was given, it resolves, and the registry record agrees
                 with the cited title, first-author surname and year.
  MATCHED        No DOI was given; a registry search returned a record that
                 agrees with the cited title, first-author surname and year.
                 The matched DOI is reported as a suggestion.
  MISMATCH       A registry record was retrieved, but at least one of title,
                 first-author surname or year disagrees with the citation.
  DOI_NOT_FOUND  A DOI was given and doi.org reports that it does not exist.
  NOT_FOUND      No DOI was given and no registry record met the thresholds.
                 This is NOT proof of fabrication: books, theses, reports and
                 older or regional works often have no DOI.
  UNCHECKED      The entry could not be checked (network failure, missing
                 title, or metadata unavailable). Never treat as verified.

Flags (independent of status), taken from Crossref "updated-by" records:
  retracted, expression-of-concern, correction, withdrawal, other-update

Exit codes: 0 = every entry VERIFIED or MATCHED with no retraction flags;
            1 = at least one entry needs attention; 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

__version__ = "0.2.0"

TITLE_THRESHOLD = 0.90
SEARCH_ROWS = 5
REQUEST_TIMEOUT = 8          # seconds per request
MAX_CONNECTION_FAILURES = 3  # consecutive failed connections before giving up
PAUSE_SECONDS = 0.2

STATUS_ORDER = [
    "DOI_NOT_FOUND",
    "MISMATCH",
    "NOT_FOUND",
    "UNCHECKED",
    "MATCHED",
    "VERIFIED",
]

FLAG_TYPES = {
    "retraction": "retracted",
    "removal": "retracted",
    "expression_of_concern": "expression-of-concern",
    "expression-of-concern": "expression-of-concern",
    "correction": "correction",
    "erratum": "correction",
    "corrigendum": "correction",
    "withdrawal": "withdrawal",
}


# --------------------------------------------------------------------------
# Input parsing
# --------------------------------------------------------------------------

class InputError(Exception):
    pass


def _read_braced(text: str, i: int) -> tuple[str, int]:
    """Read a {...} value starting at text[i] == '{'. Returns (inner, next_i)."""
    depth = 0
    start = i
    while i < len(text):
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1:i], i + 1
        i += 1
    raise InputError("unbalanced braces in BibTeX value")


def _read_quoted(text: str, i: int) -> tuple[str, int]:
    """Read a "..." value starting at text[i] == '"'."""
    depth = 0
    j = i + 1
    while j < len(text):
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == '"' and depth == 0:
            return text[i + 1:j], j + 1
        j += 1
    raise InputError("unterminated quoted BibTeX value")


def parse_bibtex(text: str) -> list[dict]:
    """Minimal BibTeX parser: @type{key, field = {v} | "v" | bare, ...}.

    Skips @comment, @preamble and @string. String macros and '#'
    concatenation are not expanded; such values are kept verbatim.
    """
    entries = []
    i = 0
    while True:
        at = text.find("@", i)
        if at < 0:
            break
        m = re.match(r"@\s*([A-Za-z]+)\s*([{(])", text[at:])
        if not m:
            i = at + 1
            continue
        etype = m.group(1).lower()
        open_pos = at + m.end() - 1
        if etype in ("comment", "preamble", "string"):
            try:
                if text[open_pos] == "{":
                    _, i = _read_braced(text, open_pos)
                else:
                    i = text.index(")", open_pos) + 1
            except (InputError, ValueError):
                i = open_pos + 1
            continue
        body, i = _read_braced(text, open_pos) if text[open_pos] == "{" else (
            text[open_pos + 1:text.index(")", open_pos)], text.index(")", open_pos) + 1)
        key, _, rest = body.partition(",")
        fields = {}
        j = 0
        while j < len(rest):
            fm = re.match(r"\s*([A-Za-z][\w\-:.]*)\s*=\s*", rest[j:])
            if not fm:
                j += 1
                continue
            name = fm.group(1).lower()
            j += fm.end()
            if j >= len(rest):
                break
            if rest[j] == "{":
                value, j = _read_braced(rest, j)
            elif rest[j] == '"':
                value, j = _read_quoted(rest, j)
            else:
                vm = re.match(r"[^,}]*", rest[j:])
                value = vm.group(0).strip()
                j += vm.end()
            fields[name] = " ".join(value.split())
        entries.append({"type": etype, "key": key.strip(), "fields": fields})
    return entries


def split_bib_authors(value: str) -> list[str]:
    if not value:
        return []
    parts = re.split(r"\s+and\s+", value.strip())
    return [p.strip() for p in parts if p.strip()]


def bib_to_reference(entry: dict) -> dict:
    f = entry["fields"]
    doi = f.get("doi", "")
    if not doi:
        url = f.get("url", "")
        m = re.search(r"doi\.org/(10\.\S+)", url)
        if m:
            doi = m.group(1)
    return {
        "id": entry["key"],
        "title": f.get("title", ""),
        "authors": split_bib_authors(f.get("author", "")),
        "year": f.get("year", ""),
        "doi": doi,
        "container": f.get("journal") or f.get("booktitle") or f.get("publisher", ""),
        "type": entry["type"],
    }


def load_references(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    if path.lower().endswith(".json"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise InputError(f"invalid JSON in {path}: {exc}") from exc
        if isinstance(data, dict) and "references" in data:
            data = data["references"]
        if not isinstance(data, list):
            raise InputError("JSON input must be a list of references")
        refs = []
        for n, item in enumerate(data, 1):
            if not isinstance(item, dict):
                raise InputError(f"JSON reference #{n} is not an object")
            authors = item.get("authors", [])
            if isinstance(authors, str):
                authors = split_bib_authors(authors)
            refs.append({
                "id": str(item.get("id") or f"ref{n}"),
                "title": str(item.get("title") or ""),
                "authors": [str(a) for a in authors],
                "year": str(item.get("year") or ""),
                "doi": str(item.get("doi") or ""),
                "container": str(item.get("container") or ""),
                "type": str(item.get("type") or ""),
            })
        return refs
    entries = parse_bibtex(text)
    if not entries:
        raise InputError(f"no BibTeX entries found in {path}")
    return [bib_to_reference(e) for e in entries]


# --------------------------------------------------------------------------
# Normalisation and comparison
# --------------------------------------------------------------------------

_LATEX_ACCENT = re.compile(r"\\[`'^\"~=.uvHtcdbrk]\s*\{?([A-Za-z])\}?")
_LATEX_CMD = re.compile(r"\\[A-Za-z]+\*?")


def strip_latex(s: str) -> str:
    s = _LATEX_ACCENT.sub(r"\1", s)
    s = s.replace("\\&", "&").replace("--", "-")
    s = _LATEX_CMD.sub(" ", s)
    return s.replace("{", "").replace("}", "").replace("$", "")


def fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


def strip_markup(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s)


_NOTICE_PREFIX = re.compile(r"^\s*(retracted|withdrawn|retraction|expression of concern)\s*[:.\-]\s*", re.I)


def norm_title(s: str) -> str:
    s = fold(strip_markup(strip_latex(s or ""))).lower()
    s = _NOTICE_PREFIX.sub("", s)
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def title_similarity(a: str, b: str) -> float:
    na, nb = norm_title(a), norm_title(b)
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def titles_agree(cited: str, record_titles: list[str]) -> tuple[bool, float, str]:
    """Return (agree, best_score, note). Allows an omitted subtitle."""
    best, note = 0.0, ""
    for rt in record_titles:
        score = title_similarity(cited, rt)
        if score > best:
            best, note = score, ""
        nc, nr = norm_title(cited), norm_title(rt)
        shorter, longer = sorted((nc, nr), key=len)
        if len(shorter) >= 20 and longer.startswith(shorter):
            if best < TITLE_THRESHOLD:
                best, note = max(best, TITLE_THRESHOLD), "title agrees except for an omitted subtitle"
    return best >= TITLE_THRESHOLD, round(best, 3), note


def surname(author: str) -> str:
    a = strip_latex(author).strip()
    if not a:
        return ""
    if "," in a:
        last = a.split(",", 1)[0]
    else:
        tokens = a.split()
        last = tokens[-1] if tokens else ""
        # Keep lowercase particles ("van der Waals") with the surname.
        k = len(tokens) - 2
        while k >= 0 and tokens[k][:1].islower():
            last = tokens[k] + " " + last
            k -= 1
    return re.sub(r"[^a-z]", "", fold(last).lower())


def record_first_surname(record: dict) -> str:
    authors = record.get("author") or []
    if not authors:
        return ""
    first = next((a for a in authors if a.get("sequence") == "first"), authors[0])
    fam = first.get("family") or first.get("name") or first.get("literal") or ""
    return re.sub(r"[^a-z]", "", fold(fam).lower())


def surnames_agree(cited: str, record: str) -> bool:
    if not cited or not record:
        return False
    # Allow particles and compound surnames ("vanderwaals" vs "waals").
    return cited == record or cited.endswith(record) or record.endswith(cited)


def record_years(record: dict) -> list[int]:
    years = []
    for key in ("issued", "published-print", "published-online", "published"):
        parts = (record.get(key) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            try:
                years.append(int(parts[0][0]))
            except (TypeError, ValueError):
                pass
    return sorted(set(years))


def record_titles(record: dict) -> list[str]:
    t = record.get("title") or []
    if isinstance(t, str):
        t = [t]
    out = list(t)
    for sub in record.get("subtitle") or []:
        for base in t:
            out.append(f"{base}: {sub}")
    return [x for x in out if x]


def record_flags(record: dict) -> list[dict]:
    flags = []
    for upd in record.get("updated-by") or []:
        kind = (upd.get("type") or "").lower()
        label = FLAG_TYPES.get(kind, "other-update")
        parts = (upd.get("updated") or {}).get("date-parts") or [[None]]
        flags.append({
            "flag": label,
            "notice_doi": upd.get("DOI", ""),
            "year": parts[0][0] if parts and parts[0] else None,
            "source": upd.get("source", ""),
        })
    if not flags:
        title = " ".join(record_titles(record)).upper()
        if title.startswith("RETRACTED") or title.startswith("WITHDRAWN"):
            flags.append({"flag": "retracted", "notice_doi": "", "year": None,
                          "source": "title prefix"})
    return flags


def compare(ref: dict, record: dict) -> dict:
    """Compare a citation with a registry record. Pure function."""
    t_ok, t_score, t_note = titles_agree(ref["title"], record_titles(record))
    cited_first = surname(ref["authors"][0]) if ref["authors"] else ""
    rec_first = record_first_surname(record)
    years = record_years(record)
    try:
        cited_year = int(re.search(r"\d{4}", ref["year"]).group(0)) if ref["year"] else None
    except AttributeError:
        cited_year = None

    problems, notes = [], []
    if not t_ok:
        problems.append("title")
    if t_note:
        notes.append(t_note)
    if cited_first and rec_first:
        if not surnames_agree(cited_first, rec_first):
            problems.append("first_author")
    elif not cited_first:
        notes.append("citation has no author; author not compared")
    else:
        notes.append("registry record lists no author; author not compared")
    if cited_year and years:
        if cited_year not in years:
            problems.append("year")
    elif not cited_year:
        notes.append("citation has no year; year not compared")
    else:
        notes.append("registry record has no date; year not compared")

    return {
        "problems": problems,
        "notes": notes,
        "title_similarity": t_score,
        "cited_first_author": cited_first,
        "record_first_author": rec_first,
        "record_years": years,
    }


# --------------------------------------------------------------------------
# Network layer (replaceable for tests)
# --------------------------------------------------------------------------

class NetworkError(Exception):
    pass


class RegistriesUnreachable(NetworkError):
    """Raised once the client has given up on reaching the registries."""


class HttpClient:
    """GET JSON with retries. Optional record/replay of responses.

    Transient server answers (429, 5xx) are retried. Connection failures
    (no route, DNS failure, refused, timed out) are counted; after
    `max_failures` consecutive ones the client gives up and every later
    request fails at once with RegistriesUnreachable, so an offline run ends
    in seconds instead of minutes."""

    def __init__(self, user_agent: str, replay: dict | None = None,
                 record: dict | None = None, pause: float = PAUSE_SECONDS,
                 timeout: float = REQUEST_TIMEOUT,
                 max_failures: int = MAX_CONNECTION_FAILURES):
        self.user_agent = user_agent
        self.replay = replay
        self.record = record
        self.pause = pause
        self.timeout = timeout
        self.max_failures = max_failures
        self.failures = 0          # consecutive connection failures
        self.unreachable = ""      # set once the client has given up

    def get_json(self, url: str, accept: str = "application/json") -> tuple[int, object]:
        if self.replay is not None:
            if url not in self.replay:
                raise NetworkError(f"no recorded response for {url}")
            hit = self.replay[url]
            return hit["status"], hit["body"]
        if self.unreachable:
            raise RegistriesUnreachable(self.unreachable)
        req = urllib.request.Request(url, headers={
            "User-Agent": self.user_agent, "Accept": accept})
        last_exc = None
        for attempt in range(3):
            if self.pause:
                time.sleep(self.pause * (1 + 4 * attempt))
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    status, raw = resp.status, resp.read()
                body = json.loads(raw.decode("utf-8")) if raw else None
            except urllib.error.HTTPError as exc:
                self.failures = 0
                if exc.code in (429, 500, 502, 503, 504):
                    last_exc = exc
                    continue
                status, body = exc.code, None
            except json.JSONDecodeError as exc:
                self.failures = 0
                last_exc = exc
                continue
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                self.failures += 1
                last_exc = exc
                if self.failures >= self.max_failures:
                    self.unreachable = (
                        f"registries unreachable: {self.failures} connections in a row "
                        f"failed (last error: {exc}); entries after this point were "
                        "not checked")
                    raise RegistriesUnreachable(self.unreachable)
                continue
            self.failures = 0
            if self.record is not None:
                self.record[url] = {"status": status, "body": _slim(body)}
            return status, body
        raise NetworkError(f"{url}: {last_exc}")


_BULKY_KEYS = ("reference", "license", "link", "assertion", "funder",
               "content-domain", "indexed", "deposited", "resource")


def _slim(body):
    """Drop bulky fields the comparison never reads, to keep fixtures small."""
    if isinstance(body, dict):
        msg = body.get("message")
        if isinstance(msg, dict):
            for item in msg.get("items") or [msg]:
                for k in _BULKY_KEYS:
                    item.pop(k, None)
        else:
            for k in _BULKY_KEYS:
                body.pop(k, None)
    return body


def clean_doi(doi: str) -> str:
    d = doi.strip()
    d = re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", d, flags=re.I)
    d = re.sub(r"^doi:\s*", "", d, flags=re.I)
    return d.rstrip(".").strip()


def doi_exists(client: HttpClient, doi: str) -> bool | None:
    """True/False from the doi.org handle API; None if inconclusive."""
    url = "https://doi.org/api/handles/" + urllib.parse.quote(doi, safe="/")
    status, body = client.get_json(url)
    if status == 200 and isinstance(body, dict) and body.get("responseCode") == 1:
        return True
    if status == 404 or (isinstance(body, dict) and body.get("responseCode") == 100):
        return False
    return None


def fetch_doi_record(client: HttpClient, doi: str) -> tuple[dict | None, str]:
    """Return (record, source). Crossref first, then doi.org content negotiation."""
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/")
    status, body = client.get_json(url)
    if status == 200 and isinstance(body, dict) and isinstance(body.get("message"), dict):
        return body["message"], "crossref"
    try:
        url = "https://doi.org/" + urllib.parse.quote(doi, safe="/")
        status, body = client.get_json(url, accept="application/vnd.citationstyles.csl+json")
        if status == 200 and isinstance(body, dict):
            return body, "doi.org"
    except NetworkError:
        pass
    return None, ""


def search_crossref(client: HttpClient, ref: dict) -> list[dict]:
    q = " ".join(x for x in [strip_latex(ref["title"]),
                             surname(ref["authors"][0]) if ref["authors"] else "",
                             ref["year"]] if x)
    params = {"query.bibliographic": q, "rows": str(SEARCH_ROWS),
              "select": "DOI,title,subtitle,author,issued,published-print,"
                        "published-online,container-title,type,updated-by"}
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(params)
    status, body = client.get_json(url)
    if status != 200 or not isinstance(body, dict):
        raise NetworkError(f"Crossref search returned HTTP {status}")
    return (body.get("message") or {}).get("items") or []


# --------------------------------------------------------------------------
# Verification
# --------------------------------------------------------------------------

def summarise_record(record: dict, source: str) -> dict:
    authors = record.get("author") or []
    first = authors[0] if authors else {}
    container = record.get("container-title") or ""
    if isinstance(container, list):
        container = container[0] if container else ""
    return {
        "source": source,
        "doi": record.get("DOI", ""),
        "title": (record_titles(record) or [""])[0],
        "first_author": " ".join(x for x in [first.get("given", ""),
                                             first.get("family", "") or first.get("name", "")] if x),
        "years": record_years(record),
        "container": container,
        "type": record.get("type", ""),
    }


def verify_reference(client: HttpClient, ref: dict) -> dict:
    result = {"id": ref["id"], "cited": ref, "status": "UNCHECKED",
              "reason": "", "record": None, "comparison": None,
              "flags": [], "suggested_doi": "", "evidence": [],
              "closest_candidate": None}
    doi = clean_doi(ref["doi"]) if ref["doi"] else ""
    try:
        if doi:
            exists = doi_exists(client, doi)
            result["evidence"].append(f"https://doi.org/api/handles/{doi}")
            if exists is False:
                result["status"] = "DOI_NOT_FOUND"
                result["reason"] = "doi.org reports that this DOI does not exist"
                return result
            record, source = fetch_doi_record(client, doi)
            if record is None:
                result["reason"] = ("DOI exists but no metadata could be retrieved; "
                                    "check it manually at https://doi.org/" + doi)
                return result
            result["evidence"].append(
                f"https://api.crossref.org/works/{doi}" if source == "crossref"
                else f"https://doi.org/{doi}")
            cmp_ = compare(ref, record)
            result.update(record=summarise_record(record, source), comparison=cmp_,
                          flags=record_flags(record))
            if cmp_["problems"]:
                result["status"] = "MISMATCH"
                result["reason"] = "DOI resolves to a record whose " + \
                    ", ".join(cmp_["problems"]) + " disagree(s) with the citation"
            else:
                result["status"] = "VERIFIED"
            return result

        if not norm_title(ref["title"]):
            result["reason"] = "no title and no DOI; nothing to search for"
            return result
        items = search_crossref(client, ref)
        result["evidence"].append("Crossref query.bibliographic search")
        best = None
        for item in items:
            cmp_ = compare(ref, item)
            if not cmp_["problems"]:
                best = (item, cmp_)
                break
        if best:
            item, cmp_ = best
            result.update(status="MATCHED", record=summarise_record(item, "crossref"),
                          comparison=cmp_, flags=record_flags(item),
                          suggested_doi=item.get("DOI", ""))
            result["evidence"].append(f"https://api.crossref.org/works/{item.get('DOI', '')}")
            return result
        result["status"] = "NOT_FOUND"
        closest = None
        for item in items:
            score = titles_agree(ref["title"], record_titles(item))[1]
            if closest is None or score > closest[0]:
                closest = (score, item)
        if closest:
            # Kept apart from "record": a candidate is NOT this reference, and its
            # DOI must not end up where a user would copy a DOI into a .bib file.
            result["closest_candidate"] = summarise_record(
                closest[1], "crossref (closest candidate, not a match)")
            result["comparison"] = compare(ref, closest[1])
        result["reason"] = ("no Crossref record matched title, first author and year; "
                            "not proof of fabrication (books, theses, reports and many "
                            "older works have no DOI) - check the original source")
        return result
    except NetworkError as exc:
        result["status"] = "UNCHECKED"
        result["reason"] = f"network error: {exc}"
        return result


def verify_all(client: HttpClient, refs: list[dict], progress=None) -> list[dict]:
    """Verify every reference. `progress(i, n, result)` is called after each."""
    results = []
    for i, ref in enumerate(refs, 1):
        results.append(verify_reference(client, ref))
        if progress:
            progress(i, len(refs), results[-1])
    return results


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

def needs_attention(r: dict) -> bool:
    if r["status"] not in ("VERIFIED", "MATCHED"):
        return True
    return any(f["flag"] in ("retracted", "expression-of-concern", "withdrawal")
               for f in r["flags"])


LEADING_FLAGS = (("retracted", "RETRACTED"), ("withdrawal", "WITHDRAWN"))


def leading_flag(r: dict) -> str:
    """RETRACTED or WITHDRAWN if the record carries that notice, else ''."""
    names = {f["flag"] for f in r["flags"]}
    for flag, label in LEADING_FLAGS:
        if flag in names:
            return label
    return ""


def display_status(r: dict) -> str:
    """Status as shown to people: a retraction comes before the metadata status."""
    lead = leading_flag(r)
    return f"{lead} (metadata: {r['status']})" if lead else r["status"]


def _md(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def render_markdown(results: list[dict], input_name: str, checked_at: str) -> str:
    counts = {s: 0 for s in STATUS_ORDER}
    for r in results:
        counts[r["status"]] += 1
    flagged = [r for r in results if r["flags"]]
    lines = [
        "# Reference verification report",
        "",
        f"- Input: `{input_name}`",
        f"- Entries checked: {len(results)}",
        f"- Checked at (UTC): {checked_at}",
        f"- Tool: verify_refs.py {__version__} (sources: doi.org, Crossref REST API)",
        "",
        "## Summary",
        "",
    ]
    retracted = [r for r in results if leading_flag(r)]
    if retracted:
        lines += [f"**Retracted or withdrawn: {len(retracted)}** ("
                  + ", ".join(f"`{_md(r['id'])}`" for r in retracted)
                  + "). Read the notice before citing; the metadata status below only "
                    "says that the citation matches the registry record.", ""]
    else:
        lines += ["Retracted or withdrawn: 0.", ""]
    lines += [
        "| Status | Count |",
        "|---|---|",
    ]
    for s in STATUS_ORDER:
        lines.append(f"| {s} | {counts[s]} |")
    lines.append(f"| Entries with retraction/correction notices | {len(flagged)} |")
    lines += ["", "## Entries needing attention", ""]
    attention = [r for r in results if needs_attention(r)]
    if not attention:
        lines.append("None.")
    for r in sorted(attention, key=lambda r: (0 if leading_flag(r) else 1,
                                              STATUS_ORDER.index(r["status"]))):
        c = r["cited"]
        lead = {flag for flag, label in LEADING_FLAGS if label == leading_flag(r)}
        flag_names = sorted({f["flag"] for f in r["flags"]} - lead)
        suffix = f" ({', '.join(flag_names)})" if flag_names else ""
        lines.append(f"### `{r['id']}` - {display_status(r)}{suffix}")
        lines.append("")
        lines.append(f"- Cited: {_md('; '.join(c['authors'][:3]) or '(no author)')}"
                     f"{' et al.' if len(c['authors']) > 3 else ''} ({_md(c['year'] or 'n.d.')}). "
                     f"*{_md(c['title'] or '(no title)')}*. DOI: {_md(c['doi'] or 'none')}")
        if r["record"]:
            rec = r["record"]
            container = f" {_md(rec['container'])}." if rec["container"] else ""
            lines.append(f"- Registry ({_md(rec['source'])}): {_md(rec['first_author'] or '(no author)')} "
                         f"({_md('/'.join(str(y) for y in rec['years']) or 'n.d.')}). "
                         f"*{_md(rec['title'])}*.{container} DOI: {_md(rec['doi'])}")
        if r.get("closest_candidate"):
            cand = r["closest_candidate"]
            container = f" {_md(cand['container'])}." if cand["container"] else ""
            lines.append("- Closest registry candidate (not a match; its DOI is left out on "
                         "purpose so that it is not copied into a .bib file): "
                         f"{_md(cand['first_author'] or '(no author)')} "
                         f"({_md('/'.join(str(y) for y in cand['years']) or 'n.d.')}). "
                         f"*{_md(cand['title'])}*.{container}")
        if r["comparison"] and r["comparison"]["problems"]:
            cmp_ = r["comparison"]
            details = []
            for p in cmp_["problems"]:
                if p == "title":
                    details.append(f"title similarity {cmp_['title_similarity']} "
                                   f"(threshold {TITLE_THRESHOLD})")
                elif p == "first_author":
                    details.append(f"first author '{cmp_['cited_first_author']}' vs "
                                   f"'{cmp_['record_first_author']}'")
                elif p == "year":
                    details.append(f"year {_md(c['year'])} vs "
                                   f"{'/'.join(str(y) for y in cmp_['record_years'])}")
            lines.append("- Disagreement: " + "; ".join(details))
        if r["reason"]:
            lines.append(f"- Reason: {_md(r['reason'])}")
        for f in r["flags"]:
            lines.append(f"- **Notice: {f['flag']}**"
                         f"{' (' + str(f['year']) + ')' if f['year'] else ''}"
                         f"{' - notice DOI ' + f['notice_doi'] if f['notice_doi'] else ''}"
                         f"{' - source: ' + f['source'] if f['source'] else ''}")
        lines.append("")
    lines += ["## All entries", "",
              "| ID | Status | Title similarity | Flags | Registry DOI |",
              "|---|---|---|---|---|"]
    for r in results:
        sim = r["comparison"]["title_similarity"] if r["comparison"] else ""
        flags = ", ".join(sorted({f["flag"] for f in r["flags"]}))
        doi = (r["record"] or {}).get("doi", "")
        lines.append(f"| `{_md(r['id'])}` | {display_status(r)} | {sim} | {_md(flags)} | {_md(doi)} |")
    lines += ["", "## How to read this report", "",
              "- VERIFIED and MATCHED mean the bibliographic metadata agrees with a "
              "registry record. They do not mean the source supports the claim it is "
              "cited for; that still requires reading the source.",
              "- NOT_FOUND means no DOI-registered record matched. It is not proof that "
              "the reference is fabricated.",
              "- UNCHECKED means the entry was not checked. Do not treat it as verified.",
              "- RETRACTED or WITHDRAWN is shown before the metadata status: the citation "
              "can match the registry record exactly and still point to a retracted work.",
              "- The Registry DOI column shows only DOIs of records that the citation was "
              "checked against. A closest candidate for a NOT_FOUND entry is a different "
              "work, so its DOI is not shown.",
              ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("input", help="references file: .bib or .json")
    p.add_argument("--md", help="write the Markdown report here (default: stdout)")
    p.add_argument("--json", help="also write the full JSON results here")
    p.add_argument("--mailto", default=os.environ.get("CROSSREF_MAILTO", ""),
                   help="optional contact address for Crossref's polite pool; "
                        "omitted unless given")
    p.add_argument("--record", help="save raw registry responses to this JSON file")
    p.add_argument("--replay", help="use raw responses from this JSON file instead "
                                    "of the network (offline, reproducible)")
    p.add_argument("--timeout", type=float, default=REQUEST_TIMEOUT,
                   help=f"seconds to wait for each registry request (default {REQUEST_TIMEOUT})")
    p.add_argument("--quiet", action="store_true",
                   help="do not print per-entry progress (errors and the final "
                        "summary line are still printed)")
    p.add_argument("--checked-at", help=argparse.SUPPRESS)
    p.add_argument("--version", action="version", version=__version__)
    args = p.parse_args(argv)

    try:
        refs = load_references(args.input)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    ua = f"source-verification-skill/{__version__} (+https://www.crossref.org/documentation/retrieve-metadata/rest-api/)"
    if args.mailto:
        ua += f" mailto:{args.mailto}"
    replay = None
    if args.replay:
        with open(args.replay, encoding="utf-8") as fh:
            replay = json.load(fh)["responses"]
    record = {} if args.record else None
    client = HttpClient(ua, replay=replay, record=record,
                        pause=0 if replay is not None else PAUSE_SECONDS,
                        timeout=args.timeout)

    def say(msg: str) -> None:
        print(msg, file=sys.stderr, flush=True)

    if not args.quiet:
        say(f"Checking {len(refs)} entries "
            + ("(replaying recorded responses; no network used)." if replay is not None
               else f"against doi.org and Crossref (timeout {args.timeout:g} s per request; "
                    f"stops after {MAX_CONNECTION_FAILURES} failed connections in a row)."))
    warned = []

    def progress(i: int, n: int, r: dict) -> None:
        if client.unreachable and not warned:
            warned.append(True)
            say("error: could not reach doi.org or api.crossref.org "
                f"({client.unreachable}). The remaining entries are marked UNCHECKED "
                "without further network attempts. Check the internet connection or "
                "proxy settings and run again; to see the example offline, use "
                "--replay tests/fixtures/demo-responses.json.")
        if not args.quiet:
            say(f"[{i}/{n}] {r['id']}: {display_status(r)}")

    results = verify_all(client, refs, progress)
    checked_at = args.checked_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    report = render_markdown(results, os.path.basename(args.input), checked_at)

    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(report)
    else:
        sys.stdout.write(report)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"tool_version": __version__, "checked_at": checked_at,
                       "results": results}, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    if record is not None:
        with open(args.record, "w", encoding="utf-8") as fh:
            json.dump({"recorded_at": checked_at, "responses": record}, fh,
                      indent=1, ensure_ascii=False, sort_keys=True)
            fh.write("\n")
    say(summary_line(results, args.md, args.json))
    return 1 if any(needs_attention(r) for r in results) else 0


def summary_line(results: list[dict], md_path: str | None, json_path: str | None) -> str:
    """One human-readable line: what was checked, what needs attention, where the
    report is, and what the exit code means."""
    counts = {s: 0 for s in STATUS_ORDER}
    for r in results:
        counts[r["status"]] += 1
    parts = ", ".join(f"{counts[s]} {s}" for s in STATUS_ORDER if counts[s])
    attention = sum(1 for r in results if needs_attention(r))
    retracted = sum(1 for r in results if leading_flag(r))
    line = f"Check complete: {len(results)} entries ({parts}); {attention} need attention"
    if retracted:
        line += f", including {retracted} retracted or withdrawn"
    line += f". Report: {md_path or 'standard output'}"
    if json_path:
        line += f"; JSON: {json_path}"
    line += "."
    if attention:
        line += " Exit code 1 = at least one entry needs attention (see the report)."
    return line


if __name__ == "__main__":
    sys.exit(main())
