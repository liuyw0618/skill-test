# Installing the Skills

Each Skill is a folder under [`skills/`](skills/). Installing means copying
the folder, unchanged, to where your agent loads Skills from. Every command
below copies **all five** folders. To install only some of them, copy just
those folders.

All commands are run from the root of this repository, after
`git clone https://github.com/liuyw0618/skill-test.git` and
`cd skill-test` (or after downloading the ZIP from GitHub and extracting
it). Then restart the agent session.

## Requirements

- Python 3.8 or later on the machine where the agent runs its commands.
  On Windows, the command is usually `python` (or `py -3`), not `python3`.
- S3 (simulation-figures) also needs NumPy, Matplotlib, SciPy, h5py and
  pypdf:
  - macOS, Linux: `python3 -m pip install -r requirements.txt`
  - Windows: `python -m pip install -r requirements.txt`
- S5 (source-verification) needs internet access to `doi.org` and
  `api.crossref.org`. Without it, the script stops after three failed
  connections and marks the entries UNCHECKED.

## Claude Code

Personal Skills folder: `~/.claude/skills/` (on Windows,
`%USERPROFILE%\.claude\skills\`).

macOS, Linux:

```bash
mkdir -p ~/.claude/skills && cp -R skills/* ~/.claude/skills/
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null; Copy-Item -Recurse -Force skills\* "$HOME\.claude\skills\"
```

For a single project instead, copy them into that project's
`.claude/skills/` folder.

## Codex

Personal Skills folder: `~/.codex/skills/` (on Windows,
`%USERPROFILE%\.codex\skills\`).

macOS, Linux:

```bash
mkdir -p ~/.codex/skills && cp -R skills/* ~/.codex/skills/
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.codex\skills" | Out-Null; Copy-Item -Recurse -Force skills\* "$HOME\.codex\skills\"
```

## Antigravity

Workspace Skills folder: `.agents/skills/` at the root of the project (the
folder you open in Antigravity). Run the command from that project's root,
and replace `/path/to/skill-test` with where you cloned this repository.

macOS, Linux:

```bash
mkdir -p .agents/skills && cp -R /path/to/skill-test/skills/* .agents/skills/
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force ".agents\skills" | Out-Null; Copy-Item -Recurse -Force C:\path\to\skill-test\skills\* ".agents\skills\"
```

## Claude apps (claude.ai, desktop) - zip upload

The apps take one zip per Skill, with the Skill's folder at the top level
of the zip. Code execution must be enabled in the app's settings for the
scripts to run. These commands write five zips (`paper-review.zip`, ...)
into the repository root, leaving out Python caches.

macOS, Linux:

```bash
(cd skills && for d in */; do zip -qr "../${d%/}.zip" "$d" -x '*__pycache__*'; done)
```

Windows PowerShell:

```powershell
Get-ChildItem skills -Directory | ForEach-Object { Compress-Archive -Path $_.FullName -DestinationPath "$($_.Name).zip" -Force }
```

Upload each zip as a custom Skill, under Settings, Capabilities (the menu
name may differ between app versions).

## Check the installation

1. Start a new session and ask the agent which Skills it has. The five
   names are `paper-review`, `latex-consistency`, `simulation-figures`,
   `reviewer-response` and `source-verification`.
2. Run one bundled script from its installed folder. This uses no network
   and should end with a line starting `Check complete: 8 entries`.

   macOS, Linux (Claude Code path; use `~/.codex/skills` or
   `.agents/skills` for the other agents):

   ```bash
   cd ~/.claude/skills/source-verification && python3 scripts/verify_refs.py examples/demo.bib --replay tests/fixtures/demo-responses.json --quiet --md demo-report.md
   ```

   Windows PowerShell:

   ```powershell
   cd "$HOME\.claude\skills\source-verification"; python scripts\verify_refs.py examples\demo.bib --replay tests\fixtures\demo-responses.json --quiet --md demo-report.md
   ```

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `python3` opens the Microsoft Store or exits with code 9009 | Windows placeholder. Use `python` or `py -3`, or install Python from python.org and tick "Add to PATH". |
| A JSON file "cannot be read" or has odd characters at the start | It was written with PowerShell `>`, which writes UTF-16LE in Windows PowerShell 5. Use the script's `--json`, `--md` or `--out` option, or `| Out-File -Encoding utf8 file`. |
| `/tmp/...: No such file or directory` on Windows | Use a relative output folder such as `out\`, or `$env:TEMP`. |
| `diff` not found on Windows | Use `git diff --no-index a b` or `Compare-Object (Get-Content a) (Get-Content b)`. |
| S5 prints `error: could not reach doi.org or api.crossref.org` | No network, or a proxy blocks the hosts. Run it where the hosts are reachable, or try the offline demo with `--replay`. |
| `ModuleNotFoundError: No module named 'numpy'` (S3) | Install the packages in `requirements.txt` with the same Python that runs the scripts. |
| The agent does not list the Skill | Check that the folder contains `SKILL.md` directly (for example `~/.claude/skills/paper-review/SKILL.md`, not `.../paper-review/paper-review/SKILL.md`), then restart the session. |
