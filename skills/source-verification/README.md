# source-verification (S5)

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
| `tests/test_verify_refs.py` | Offline tests, including reproduction of the demo. |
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

Commands for Codex (`~/.codex/skills/`), Antigravity (`.agents/skills/`)
and Windows are in [`INSTALL.md`](../../INSTALL.md) at the repository root.

Restart the session after installing. Check that the Skill is available by
asking: "Check the references in examples/demo.bib."

## Reproduce the example

From this folder:

macOS, Linux:

```bash
# 1. Offline reproduction of the committed report (no network)
python3 scripts/verify_refs.py examples/demo.bib --replay tests/fixtures/demo-responses.json --checked-at 2026-12-20T10:32:52Z --md demo-check.md
diff demo-check.md examples/demo-report.md && echo "identical"
```

```bash
# 2. Live run against the registries (needs internet access)
python3 scripts/verify_refs.py examples/demo.bib --md live-report.md
```

```bash
# 3. Test suite (offline)
python3 -m unittest discover -s tests -v
```

Windows PowerShell:

```powershell
python scripts\verify_refs.py examples\demo.bib --replay tests\fixtures\demo-responses.json --checked-at 2026-12-20T10:32:52Z --md demo-check.md
if (Compare-Object (Get-Content demo-check.md) (Get-Content examples\demo-report.md)) { "DIFFERENT" } else { "identical" }
python scripts\verify_refs.py examples\demo.bib --md live-report.md
python -m unittest discover -s tests -v
```

On Windows (PowerShell), write `python` instead of `python3` (`python3`
is often a Microsoft Store placeholder that exits with code 9009), use `\`
or `/` in paths, and write reports with the script's own `--md`/`--json`/
`--out` options rather than `>`, which writes UTF-16 in Windows PowerShell 5.

While it runs, the script prints one progress line per entry to stderr
(`[3/8] wakefield1998: RETRACTED (metadata: VERIFIED)`) and ends with a
summary line (`Check complete: 8 entries (...); 5 need attention ... Report:
demo-check.md ...`). Exit code 1 means at least one entry needs attention;
it is not a crash.

Without network access, each request gives up after 8 seconds
(`--timeout`), and after 3 failed connections in a row the script stops
trying. It prints `error: could not reach doi.org or api.crossref.org ...`
and marks the remaining entries UNCHECKED. An offline run therefore ends in
seconds, not minutes.

Expected statuses for the live run: 3 VERIFIED (one of them retracted, shown
as `RETRACTED (metadata: VERIFIED)`), 1 MATCHED, 2 MISMATCH, 1
DOI_NOT_FOUND, 1 NOT_FOUND. For the NOT_FOUND entry the report describes
the closest registry candidate but leaves out its DOI, because that DOI
belongs to a different work. A live run
can differ from the committed report if a registry record changes later; the
date of each run is printed in the report.

## Licence

MIT; see [`LICENSE`](LICENSE).

## Privacy

Only reference metadata (titles, author names, years, DOIs) is sent, and only
to doi.org and api.crossref.org. No manuscript text is sent. No contact
address is sent unless you pass `--mailto`.
