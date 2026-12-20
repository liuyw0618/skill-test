# source-verification (free Skill)

Checks every reference in a bibliography against public DOI registries
(doi.org and Crossref) and reports which entries exist and are cited
correctly, which disagree with the registry record, which DOIs do not exist,
and which papers have been retracted or corrected.

The Skill instructions are in [`SKILL.md`](SKILL.md). This file covers
installation and reproducing the example.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | Instructions the agent follows. |
| `LICENSE` | MIT licence for this Skill. |
| `scripts/verify_refs.py` | Deterministic checker. Python 3.8+, standard library only. |
| `examples/demo.bib` | Demonstration input: 4 correct real references, 4 altered or invented ones. |
| `examples/demo-report.md` | Real output of a live run on 2026-12-20. |
| `examples/demo-results.json` | Same run, machine-readable. |
| `tests/test_verify_refs.py` | Offline tests (23), including reproduction of the demo. |
| `tests/fixtures/demo-responses.json` | Registry responses recorded during the live run. |

## Install

The Skill is a folder. Install it by placing the whole folder where your
agent loads Skills from.

- **Claude Code (personal):** copy the folder to
  `~/.claude/skills/source-verification/`.
- **Claude Code (one project):** copy it to
  `<project>/.claude/skills/source-verification/`.
- **Claude apps:** zip the folder (the zip must contain the
  `source-verification/` folder at its top level) and upload it as a custom
  Skill. Code execution must be enabled for the script to run; if that
  sandbox cannot reach `doi.org` and `api.crossref.org`, the Skill falls back
  to manual mode with web tools, or reports every entry as UNCHECKED.

Restart the session after installing. Check that the Skill is available by
asking: "Check the references in examples/demo.bib."

## Reproduce the example

From this folder:

```bash
# 1. Offline, byte-for-byte reproduction of the committed report
python3 scripts/verify_refs.py examples/demo.bib \
  --replay tests/fixtures/demo-responses.json \
  --checked-at 2026-12-20T10:32:52Z > /tmp/report.md
diff /tmp/report.md examples/demo-report.md && echo "identical"
```

```bash
# 2. Live run against the registries (needs internet access)
python3 scripts/verify_refs.py examples/demo.bib
```

```bash
# 3. Test suite (offline)
python3 -m unittest discover -s tests -v
```

Expected statuses for the live run: 3 VERIFIED (one of them flagged as
retracted), 1 MATCHED, 2 MISMATCH, 1 DOI_NOT_FOUND, 1 NOT_FOUND. A live run
can differ from the committed report if a registry record changes later; the
date of each run is printed in the report.

## Licence

MIT; see [`LICENSE`](LICENSE). This licence covers this free Skill only,
not the paid pack.

## Privacy

Only reference metadata (titles, author names, years, DOIs) is sent, and only
to doi.org and api.crossref.org. No manuscript text is sent. No contact
address is sent unless you pass `--mailto`.
