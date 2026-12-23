# Research and Mathematical Modelling Skills

Five Agent Skills that help researchers who write in LaTeX and run MATLAB
or Python simulations check and prepare **their own** manuscripts. Each
Skill is a folder with a `SKILL.md` that tells the agent what to do,
bundled Python scripts that do the checking, a worked example and an
offline test suite.

**Free and open source under the [MIT licence](LICENSE).** No account and
no data collection. The scripts run on your machine. Only S5
makes network requests, and only to the public DOI registries.

## The five Skills

| Skill | Folder | What it does | Needs |
|---|---|---|---|
| S1 Six-axis paper review | [`skills/paper-review`](skills/paper-review/) | Pre-submission review of your manuscript on six axes. Every finding cites `file:line` and a verbatim quote; a checker rejects unanchored or invented findings. | Python 3.8+ |
| S2 LaTeX consistency | [`skills/latex-consistency`](skills/latex-consistency/) | Undefined, duplicate and unused labels, hard-coded references, theorem counters, citation keys, and notation conflicts (as candidates), each with `file:line`. | Python 3.8+ |
| S3 Simulation figures and tables | [`skills/simulation-figures`](skills/simulation-figures/) | Builds a journal-sized vector figure and a booktabs table from `.csv`, `.npz` or `.mat` (v7, v7.3) data, with an audit log and an independent recomputation of every table number. Python only; no MATLAB needed. | Python 3.8+, packages in [`requirements.txt`](requirements.txt) |
| S4 Response to reviewers | [`skills/reviewer-response`](skills/reviewer-response/) | Splits reviewer reports into points and drafts a point-by-point response from your own change log. Checks every claimed change against the diff of the revision and marks everything else `[AUTHOR INPUT NEEDED]`. | Python 3.8+ |
| S5 Source verification | [`skills/source-verification`](skills/source-verification/) | Looks up every reference in doi.org and Crossref. Flags invented DOIs, wrong years or authors, and retracted papers. | Python 3.8+, internet access |

Each Skill's `README.md` lists what has been tested and what is NOT RUN.
All five are tested on synthetic examples only, not yet on real
manuscripts. See [`docs/free-pack.md`](docs/free-pack.md) for the status of
each one.

What the Skills never do: write or rewrite your paper, invent references,
numbers or experiments, predict acceptance, or help disguise AI-written
text. See [`docs/academic-integrity.md`](docs/academic-integrity.md).

## Quick start

1. Get the files: `git clone https://github.com/liuyw0618/skill-test.git`
   (or download the ZIP from GitHub and extract it).
2. Copy the five folders under `skills/` to where your agent loads Skills
   from. [`INSTALL.md`](INSTALL.md) has one command per platform: Claude
   Code, Codex, Antigravity, and the Claude apps (zip upload), for macOS,
   Linux and Windows.
3. For S3 only: `python3 -m pip install -r requirements.txt` (Windows:
   `python -m pip install -r requirements.txt`).
4. Restart the agent session and ask it, for example: "Check the
   references in refs.bib", "Check my LaTeX project for broken
   references", or "Help me answer these reviewer comments".

To try a Skill without an agent, run its example from the Skill folder.
This one works offline on every system:

```bash
cd skills/source-verification
python3 scripts/verify_refs.py examples/demo.bib --replay tests/fixtures/demo-responses.json --md demo-report.md
```

On Windows, write `python` instead of `python3`. In PowerShell, `python3`
is often a placeholder that opens the Microsoft Store and exits with code
9009. The command prints one line per entry and ends with
`Check complete: 8 entries ...; 5 need attention, including 1 retracted or
withdrawn. Report: demo-report.md ...`.

## Windows notes

The commands in the READMEs are written for macOS and Linux. On Windows
(PowerShell):

| macOS / Linux | Windows PowerShell |
|---|---|
| `python3` | `python` (or `py -3`) |
| `/tmp/out` | a relative folder such as `out\` (ignored by git), or `$env:TEMP\out` |
| `diff -u a b` | `git diff --no-index a b` (needs Git), or `Compare-Object (Get-Content a) (Get-Content b)` |
| `cmd > file.json` | Use the script's own output option (`--md`, `--json`, `--out`) wherever there is one. |

**PowerShell `>` writes UTF-16.** In Windows PowerShell 5 (the default on
Windows 10 and 11), `command > file` writes the file as UTF-16LE. Many tools
cannot read that. Use the scripts' own options (`--json file`, `--md file`,
`--out file`), which always write UTF-8. Where there is none, use
`command | Out-File -Encoding utf8 file`. PowerShell 7 writes UTF-8 by
default.

## Repository layout

| Path | Content |
|---|---|
| `skills/` | The five Skills; each folder is installed as it is. |
| `INSTALL.md` | Installation for each agent and operating system. |
| `requirements.txt` | Python packages for S3 (the others use the standard library only). |
| `docs/` | Product spec, acceptance tests, agent-session test plan, academic-integrity rules. |
| `.github/workflows/offline-skills.yml` | CI: runs every Skill's offline tests on each push and pull request. |

Run all offline tests from the repository root (macOS, Linux):

```bash
for s in skills/*/; do (cd "$s" && python3 -m unittest discover -s tests) || break; done
```

Windows PowerShell:

```powershell
Get-ChildItem skills -Directory | ForEach-Object { Push-Location $_.FullName; python -m unittest discover -s tests; Pop-Location }
```

## Licence

MIT; see [`LICENSE`](LICENSE). Each Skill folder carries the same licence
file, so a Skill copied on its own keeps its licence.
