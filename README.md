# Assess Kit

A CLI-first security-assessment tool: a thin Claude Code skill layer for
natural-language interaction, backed by deterministic Bash/PowerShell/Python
scripts that do all local filesystem work. See
[specs/001-base/](specs/001-base/) for the core workflow's spec, plan, and
design docs, [specs/002-uv-tool-distribution/](specs/002-uv-tool-distribution/)
for the installable-CLI packaging, and
[.specify/memory/constitution.md](.specify/memory/constitution.md) for the
governing engineering principles this project holds itself to.

## Installation

Install as a global CLI via [uv](https://docs.astral.sh/uv/):

```bash
uv tool install assess-cli --from git+https://github.com/Sh4d2e/assess-kit.git@vX.Y.Z
```

(replace `vX.Y.Z` with the tag of the release you want — see the
repository's [Releases](https://github.com/Sh4d2e/assess-kit/releases) page
for the most recent one). This gives you an `assess` command:

```bash
assess --version
assess init --project-root .
assess provider-select --project-root . --provider claude-code
```

Every `assess <subcommand>` accepts the same flags as its underlying script
(see [specs/002-uv-tool-distribution/contracts/cli-entry-point.md](specs/002-uv-tool-distribution/contracts/cli-entry-point.md)).
No install required if you'd rather work from a repository checkout — see
Workflow below; both paths call the exact same underlying command logic.
See [RELEASING.md](RELEASING.md) for how new versions are cut.

## Workflow

```text
assess-init  →  assess-provider-select  →  assess-constitution
                                                  │
                                          assess-define
                                                  │
                                    assess-diagram (optional, any time
                                    after provider select)
                                                  │
                                          assess-review
                                                  │
                                          assess-stride
```

1. **`assess-init`** — scaffolds `.assess/` (`integrations/`, `memory/`,
   `scripts/`, `templates/`, `workflows/`) in the target project root.
2. **`assess-provider-select --provider claude-code`** — records the chosen
   LLM provider and copies its skill mapping into `.claude/skills/`.
3. **`/assess.constitution`** (Claude Code skill) — create/update the
   assessment's own governing principles in `.assess/memory/constitution.md`.
4. **`/assess.define`** — capture a free-text system description, named
   compliance frameworks, and flag open questions for the assessor to answer.
5. **`/assess.diagram`** — submit network/dataflow/architecture diagrams
   (optional, can run any time after provider selection).
6. **`/assess.review`** — consolidate the definition (+ diagrams) into a
   traceable `elements.md`.
7. **`/assess.stride`** — map `elements.md` to the STRIDE methodology,
   producing `stride-table.md`.

Steps 1–2 are run directly (there's no `.claude/` yet for a skill to live
in); steps 3–7 are Claude Code skills that call the same scripts under the
hood.

## Repository layout

```text
scripts/{bash,powershell,python}/   Three parallel implementations of every
                                     command, sharing one CLI/JSON contract
                                     (see specs/001-base/contracts/cli-commands.md)
templates/assess-directory/         Copied into a target project's .assess/
templates/provider-mappings/        Copied into a target project's .claude/skills/
                                     (one subdirectory per supported provider)
src/assess_cli/                     The `uv tool install`-able package: a thin
                                     dispatcher (cli.py) that calls the same
                                     scripts/python/assess_*.py modules above
                                     in-process -- never a second implementation.
                                     scripts/ and templates/ are bundled into
                                     the built wheel from their locations above,
                                     not duplicated under src/.
.claude/skills/                     This repo's own skill layer (unrelated to
                                     the templates above -- these are the
                                     speckit-* commands used to build Assess
                                     Kit itself)
tests/{contract,integration,unit,packaging}/  pytest-based contract/parity
                                     tests, end-to-end flow tests, per-runtime
                                     unit tests for the common helper
                                     libraries, and packaging/install tests
```

## Running the tests

```bash
python -m pytest tests/
```

The contract tests (`tests/contract/`) run every scenario once per runtime
(Bash, PowerShell, Python) via `tests/contract/conftest.py` and assert
byte-for-byte parity of stdout JSON and generated artifacts. Bash/PowerShell
unit tests (`tests/unit/bash/*.bats`, `tests/unit/powershell/*.Tests.ps1`)
require `bats-core` / `Pester` respectively to run standalone; their logic is
also exercised indirectly through the Python-driven contract/integration
suite, which requires no extra tooling beyond `pytest` and the three script
interpreters themselves.

`tests/packaging/` additionally requires `python -m build` (`pip install
build hatchling hatch-vcs`) and, for the install/upgrade tests specifically,
`uv` itself on PATH — those two tests (`test_local_tag_install.py`,
`test_upgrade_replaces_version.py`) are skipped automatically if `uv` isn't
found, and create/delete their own throwaway Git tags on this repo's HEAD
plus install/uninstall a real (but temporary) `assess-cli` `uv tool` — they
don't touch any real release tag or leave global state behind.

## Design notes worth knowing before touching the scripts

- **Skills never touch the filesystem directly.** Every `.claude/skills/
  assess-*/SKILL.md` calls a script; the script is the only thing that reads
  or writes `.assess/`. This is what makes LLM output non-authoritative
  (constitution Principle II) and keeps the tool provider-independent
  (Principle III).
- **Internal state files use `\x1f` (ASCII Unit Separator), not tabs**, as
  the field delimiter in `*.state` files (`definition.state`,
  `diagrams.state`, `elements.state`, `stride.state`). Bash's `read` with
  `IFS=$'\t'` treats tab as IFS *whitespace* and silently collapses
  consecutive delimiters, dropping empty middle fields — switching the
  delimiter to a non-whitespace control character avoids that entire class
  of bug across all three runtimes.
- **PowerShell 5.1 writes a UTF-8 BOM by default** (`Set-Content -Encoding
  utf8`, `Add-Content -Encoding utf8`). `Write-AtomicFile`/`Add-LogEntry` in
  `Common.psm1` use `[System.IO.File]::WriteAllText`/`AppendAllText` with an
  explicit BOM-less `UTF8Encoding` so generated files match Bash/Python byte
  for byte.
- **PowerShell variable names are case-insensitive.** A `foreach` loop
  variable that only differs in case from an existing List/array variable
  (e.g. `$qtext` vs `$QText`) is the *same variable* and will silently
  clobber it. Watch for this when adding new PowerShell scripts.
- **`argparse.REMAINDER` + subparsers don't mix well.** `src/assess_cli/cli.py`
  splits `argv` by hand (subcommand name, then everything else forwarded
  verbatim) instead of using argparse subparsers with a `REMAINDER`
  positional — that combination misroutes a flag immediately following the
  subcommand (e.g. `assess init --project-root .`) as "unrecognized
  arguments." See specs/002-uv-tool-distribution/research.md §5 addendum.
