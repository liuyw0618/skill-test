---
name: source-verification
description: Check that every reference in a bibliography really exists and is cited correctly, by looking each one up in public DOI registries (doi.org, Crossref) and flagging fabricated DOIs, wrong titles, authors or years, and retracted papers. Use this whenever a researcher wants to check, audit, verify or sanity-check references, citations, a .bib file, a reference list or a "References" section; asks whether a citation is real, hallucinated or made up; is about to submit a manuscript, thesis or revision; or has a reference list drafted or cleaned up with AI help. Use it even if the user only says "can you look over my references".
license: MIT
---

# Source verification

Check a reference list against public DOI registries and report, entry by
entry, whether each reference exists and whether its title, first author and
year agree with the registry record. Flag retractions and corrections.

The value of this Skill is that every verdict is backed by a registry record
retrieved during this session. A verdict produced from memory is worth
nothing here, because the most common failure this Skill exists to catch is
a plausible reference that a language model produced from memory.

## What this Skill does and does not do

It does:

- confirm that a DOI exists (doi.org handle API);
- retrieve the registry record and compare title, first-author surname and year;
- find a DOI for entries that lack one, when a registry record clearly matches;
- report Crossref retraction, correction and expression-of-concern notices.

It does not:

- judge whether a source supports the claim it is cited for (the user must
  read the source; say so in every report);
- write, rewrite or "improve" the manuscript text;
- add, invent or recommend new references to support a claim;
- detect AI-written text or help any text avoid AI detection;
- prove that a reference is fabricated. NOT_FOUND only means "no
  DOI-registered record matched". Many books, theses, reports, standards,
  software, and older or regional works have no DOI.

If the user asks for one of the "does not" items, say that it is outside this
Skill and why, then continue with the verification. Do not do it quietly.

## Workflow

### 1. Get the references into a checkable form

- `.bib` file: use it directly.
- Pasted list, PDF or Word reference section: extract each reference into a
  JSON list with the fields `id`, `title`, `authors` (list, "Family, Given"),
  `year`, `doi`, `container` (journal or proceedings). Copy values exactly as
  written. Leave a field empty when the source does not give it; never fill
  a gap from your own knowledge, because that would verify your memory rather
  than the user's citation. Show the user the extracted table and ask them to
  confirm before checking if there are more than a few entries or if any
  extraction was uncertain.
- Only reference metadata (titles, authors, years, DOIs) is sent to the
  registries. Do not send manuscript text anywhere.

### 2. Run the checker (preferred)

From this Skill's folder:

```bash
python3 scripts/verify_refs.py path/to/refs.bib --md report.md --json report.json
```

On Windows, use `python` instead of `python3` (in PowerShell, `python3` is
often a placeholder that opens the Microsoft Store and exits with code
9009).

- Requires Python 3.8+ and outbound HTTPS to `doi.org` and `api.crossref.org`.
  Standard library only; nothing to install.
- `--mailto you@example.org` (or `CROSSREF_MAILTO`) adds a contact address to
  requests, as Crossref asks of heavy users. Only add it if the user supplies
  an address and agrees; never guess one.
- Progress is printed to stderr, one line per entry (`[3/8] key: STATUS`),
  and the run ends with one summary line: the counts, how many entries need
  attention, and where the report was written. `--quiet` drops the
  per-entry lines.
- Each request waits at most 8 seconds (`--timeout` changes this). After 3
  failed connections in a row the script stops trying, prints
  `error: could not reach doi.org or api.crossref.org ...` once, and marks
  every remaining entry UNCHECKED, so an offline run ends in seconds.
- Exit code 0 means every entry is VERIFIED or MATCHED with no retraction
  notice; 1 means at least one entry needs attention; 2 means bad input.

If any entry comes back UNCHECKED with a network error, the environment
cannot reach the registries. Go to step 3 for those entries, or tell the user
to run the command on their own machine.

### 3. Manual mode (no Python, or the script cannot reach the network)

Use web-fetch tools against the same sources and apply the same rules:

- DOI existence: `https://doi.org/api/handles/<DOI>` (`"responseCode": 1`
  means it exists; HTTP 404 / `responseCode` 100 means it does not).
- Record: `https://api.crossref.org/works/<DOI>`.
- Search without a DOI:
  `https://api.crossref.org/works?query.bibliographic=<title + first author + year>&rows=5`.

If you cannot retrieve anything at all, stop and say: "I could not reach the
DOI registries from this environment, so I have not verified any reference."
Mark every entry UNCHECKED. Do not offer a best guess about which references
"look real"; that is exactly the unreliable judgement the user is trying to
replace.

### 4. Classify each entry

Use exactly these statuses. They are what `verify_refs.py` outputs.

| Status | Meaning |
|---|---|
| VERIFIED | DOI given, it resolves, and title, first-author surname and year agree with the record. |
| MATCHED | No DOI given; a registry search found a record that agrees on title, first-author surname and year. Report its DOI as a suggestion. |
| MISMATCH | A record was retrieved but title, first author or year disagrees. Name the fields. |
| DOI_NOT_FOUND | doi.org says the DOI does not exist. |
| NOT_FOUND | No DOI given and nothing matched. Not proof of fabrication. |
| UNCHECKED | Not checked (network failure, no title, metadata unavailable). Never counts as verified. |

Agreement rules: titles agree when normalised similarity is at least 0.90
(case, LaTeX, markup, punctuation and a leading "RETRACTED:" are ignored; an
omitted subtitle is accepted); first authors agree when the surnames match
after removing accents and particles; years agree when the cited year equals
any registry date (issued, print or online). Journal names are shown but not
judged, because abbreviations vary.

Flags are independent of status: an entry can be VERIFIED and retracted.
Always surface a retraction, withdrawal or expression of concern prominently.
The script's Markdown report puts the retraction first: the status column
reads `RETRACTED (metadata: VERIFIED)` (or `WITHDRAWN (...)`), the summary
names retracted entries above the counts, and they head the list of entries
needing attention. In the JSON, `status` keeps the metadata status and the
notice is in `flags`.

For a NOT_FOUND entry the script may show the closest registry candidate.
It is a different work: never present its DOI as the DOI of the cited
reference. The report leaves the candidate's DOI out on purpose; in the
JSON it is under `closest_candidate`, not `record`.

### 5. Follow up on entries that need attention (bounded)

For MISMATCH, DOI_NOT_FOUND and NOT_FOUND you may do a small amount of extra
checking, for example a second Crossref search with a corrected title, or the
publisher's page for a book. Keep it to what the evidence supports:

- You may change a status only on the basis of a record you retrieved in this
  session, and you must cite its URL.
- For MISMATCH, show the cited values next to the registry values. Suggest a
  correction only by quoting the registry record. If the DOI points to a
  different work, say that the DOI or the citation is wrong and the user must
  decide which work they actually read.
- For NOT_FOUND, list what the user can check (library catalogue, publisher
  site, the PDF they read). Do not propose a substitute reference.

### 6. Report

Use this structure. Keep it factual; no reassurance and no alarm beyond what
the statuses say.

```markdown
## Reference check: <n> entries, <date>

**Summary:** <counts by status>. <k> entries have retraction or correction notices.

### Needs attention
<one block per entry, worst first: cited values, registry values,
the disagreement, the evidence URL, and the action for the user>

### Verified
<table: id, status, registry DOI>

### Limits of this check
- Verified means the metadata matches a registry record. It does not mean
  the source supports the claim it is cited for.
- NOT_FOUND is not proof of fabrication.
- Sources: doi.org and Crossref, retrieved <timestamp>.
```

If the script produced `report.md`, you may present it directly and add the
follow-up findings from step 5 under a separate heading, so that the user can
tell the automatic result from your additional checks.

## Example

`examples/demo.bib` holds eight entries: four real works cited correctly and
four altered or invented ones (a real DOI attached to the wrong paper, a
wrong year, a non-existent DOI, and an invented paper without a DOI).
`examples/demo-report.md` is the real output of a live run. It can be
reproduced offline with:

```bash
python3 scripts/verify_refs.py examples/demo.bib \
  --replay tests/fixtures/demo-responses.json \
  --checked-at 2026-12-20T10:32:52Z
```

## Known limitations

- Only DOI registries are consulted. Works without a DOI can at best be
  MATCHED via Crossref search, and many will be NOT_FOUND.
- Non-Crossref DOIs (for example DataCite DOIs for arXiv preprints and
  datasets) need `doi.org` content negotiation, which redirects to
  `data.crosscite.org`; if that host is blocked the entry is UNCHECKED.
- The BibTeX parser does not expand `@string` macros or `#` concatenation.
- The first-author comparison cannot tell apart two authors with the same
  surname, and it does not check the full author list.
