# Assess Kit

A CLI-first tool for running LLM-assisted software architecture security
reviews. It walks an assessor from "here's a system description and some
diagrams" to a STRIDE threat model, while keeping every step deterministic,
auditable, and reproducible outside the LLM itself.

## Who this is for

**Security professionals doing architecture reviews** — application
security engineers, threat modelers, security architects, consultants —
who want an LLM's help reading a system description and drafting a threat
model, without losing the rigor of a structured process: a defined scope,
a paper trail of what was analyzed, and a review someone else can check
your work against. Assess Kit is the scaffolding around that process; the
LLM does the reading and drafting, the tool makes sure nothing gets lost,
silently guessed, or left unauditable along the way.

## Built with, and inspired by, Spec Kit

Assess Kit's own development workflow — and a fair amount of its design
philosophy — comes from GitHub's
[Spec Kit](https://github.com/github/spec-kit). This repository is itself
built using Spec Kit's `speckit.*` commands (`.claude/skills/speckit-*/`
and `.specify/`): `/speckit-constitution` to set governing principles,
`/speckit-specify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze`
→ `/speckit-implement` to turn a feature description into shipped,
tested code (see `specs/001-base/` and `specs/002-uv-tool-distribution/`
for the actual spec/plan/tasks trail this project was built from).

Assess Kit borrows Spec Kit's central idea — **pair a thin LLM-facing skill
layer with a deterministic, scriptable execution layer, and never let the
former substitute for the latter** — and applies it to security
assessments instead of software specifications. Where Spec Kit turns a
feature description into a spec/plan/tasks trail, Assess Kit turns a
system description into a definition/elements/STRIDE-findings trail. Both
tools structure an LLM-assisted workflow as a sequence of named stages,
each with its own artifact, its own command, and its own audit trail —
Assess Kit just points that structure at security review instead of
implementation planning.

## Installation

Install as a global CLI via [uv](https://docs.astral.sh/uv/):

```bash
uv tool install assess-cli --from git+https://github.com/Sh4d2e/assess-kit.git@vX.Y.Z
```

(replace `vX.Y.Z` with a released tag — see the repository's
[Releases](https://github.com/Sh4d2e/assess-kit/releases) page for the
most recent one). This gives you an `assess` command on your PATH:

```bash
assess --version
```

No install required if you'd rather work from a repository checkout —
every example below works identically as `assess <subcommand>` (installed)
or `scripts/python/assess_<subcommand>.py` /
`scripts/bash/assess-<subcommand>.sh` /
`scripts/powershell/Assess-<Subcommand>.ps1` (checkout) — see
[Commands](#commands) for exact per-runtime invocations. See
[RELEASING.md](RELEASING.md) for how new versions are cut.

## Quickstart

```bash
cd my-project
assess init --project-root .
assess provider-select --project-root . --provider claude-code
```

From here, open the project in Claude Code and drive the rest of the
review conversationally:

```text
/assess.constitution   Scope this assessment to PCI-DSS and SOC 2 only.
/assess.define         [paste or describe your system architecture]
/assess.diagram        [point at a network/dataflow diagram file]
/assess.review
/assess.stride
```

Each `/assess.*` command is a Claude Code skill that reads your input,
drafts the relevant content, validates its own output, and then calls the
matching `assess` command to persist it — see [Commands](#commands) for
what each one actually does under the hood.

## Commands

Two commands (`init`, `provider-select`) are bootstrap steps you always run
directly — there's no `.claude/` for a skill to live in yet. The remaining
five are available both as a Claude Code skill (`/assess.*`, natural-language
input) and as a direct `assess <subcommand>` call (structured flags) —
skills are a thin layer over the exact same scripts, never a separate
implementation.

```text
assess init  →  assess provider-select  →  /assess.constitution
                                                    │
                                            /assess.define
                                                    │
                                      /assess.diagram (optional, any time
                                      after provider-select)
                                                    │
                                            /assess.review
                                                    │
                                            /assess.stride
```

### `assess init`

**Does**: Scaffolds `.assess/` (`integrations/`, `memory/`, `scripts/`,
`templates/`, `workflows/`) in the target project root. Refuses to run
again over an already-initialized project (no data loss).

**Skill**: none — run directly, before any provider/skill exists.

**Scripts**: `scripts/bash/assess-init.sh`, `scripts/python/assess_init.py`,
`scripts/powershell/Assess-Init.ps1`.

```bash
assess init --project-root .
# or, from a checkout:
python scripts/python/assess_init.py --project-root .
```

### `assess provider-select`

**Does**: Records the chosen LLM provider (`claude-code` is currently the
only supported one) in `.assess/integrations/provider.json`, and copies
that provider's skill mapping into `.claude/skills/` — this is what makes
the `/assess.*` skills below available in Claude Code.

**Skill**: none — run directly, since `.claude/skills/` doesn't exist
until this command creates it.

**Scripts**: `assess-provider-select.sh` / `assess_provider_select.py` /
`Assess-ProviderSelect.ps1`.

```bash
assess provider-select --project-root . --provider claude-code
```

### `/assess.constitution` → `assess constitution`

**Does**: Creates or updates this *assessment's* own governing principles
(scope boundaries, required compliance frameworks, evidence standards) in
`.assess/memory/constitution.md`. Warns if downstream artifacts
(definition/elements/STRIDE table) already exist and might need re-review
after a principles change — it does not silently regenerate them.

**Skill**: `assess-constitution` (`templates/provider-mappings/claude-code/assess-constitution/SKILL.md`)
— takes free-text guidance, drafts principles, validates the draft against
`specs/001-base/contracts/skill-output-schemas.md` before persisting.

**Scripts**: `assess-constitution.sh` / `assess_constitution.py` /
`Assess-Constitution.ps1`.

```bash
assess constitution --project-root . --principles "## Scope\nPCI-DSS and SOC 2 only. No findings without a concrete exploit scenario."
# or point at a file:
assess constitution --project-root . --principles-file principles.md
```

```text
/assess.constitution Scope this to PCI-DSS and SOC 2. Every finding needs a concrete exploit scenario, not just a theoretical risk.
```

### `/assess.define` → `assess define`

**Does**: Captures a free-text system description plus named compliance
frameworks in `.assess/assessment/definition.md`. Flags information gaps
as **open questions** rather than guessing — the assessor answers them
before `/assess.review`, and review still proceeds with a visible warning
if they're left unanswered.

**Skill**: `assess-define` — identifies frameworks and gaps from your
description, validates its own extraction before calling the script.

**Scripts**: `assess-define.sh` / `assess_define.py` / `Assess-Define.ps1`.

```bash
assess define --project-root . \
  --description "Customer payment API, PCI-DSS scoped, Postgres-backed, public REST gateway" \
  --framework PCI-DSS --framework SOC2 \
  --open-question "What is the data retention period for transaction records?"

# answer a flagged question later:
assess define --project-root . --answer OQ-1="Transaction records are retained 7 years."
```

```text
/assess.define Our system is a customer payment API. It's PCI-DSS and SOC 2 scoped, backed by a managed Postgres instance, fronted by a public REST gateway...
```

### `/assess.diagram` → `assess diagram`

**Does**: Stores a submitted network/dataflow/architecture diagram and
associates it with the assessment. A diagram that can't be accepted
(missing file, unsupported extension) is reported without discarding any
previously accepted diagrams. Accepts text diagrams (Mermaid `.mmd`,
PlantUML) and images (`.png`, `.jpg`, `.svg`, `.gif`) — content isn't
parsed by the script, only classified and stored.

**Skill**: `assess-diagram`.

**Scripts**: `assess-diagram.sh` / `assess_diagram.py` /
`Assess-Diagram.ps1`.

```bash
assess diagram --project-root . --file network-diagram.mmd --type network
```

```text
/assess.diagram Here's our network diagram: [attach or point at network-diagram.mmd]
```

### `/assess.review` → `assess review`

**Does**: Consolidates the definition (and any accepted diagrams) into a
single, traceable `.assess/assessment/elements.md` — every element records
whether it came from the definition text or a specific diagram (SC-004
traceability). Surfaces a warning if open questions from `/assess.define`
are still unresolved, rather than silently dropping that context. Blocks
with a clear error if no definition exists yet.

**Skill**: `assess-review` — identifies elements from the definition/diagrams,
validates the extraction (each element needs a name, description, and a
real source) before calling the script.

**Scripts**: `assess-review.sh` / `assess_review.py` / `Assess-Review.ps1`.

```bash
assess review --project-root . \
  --element "Payment Gateway|Handles card transactions|definition" \
  --element "Network Diagram DMZ|Public-facing subnet|diagram:D-1"
```

```text
/assess.review
```

### `/assess.stride` → `assess stride`

**Does**: Maps each element in `elements.md` to the
[STRIDE](https://en.wikipedia.org/wiki/STRIDE_model) methodology, producing
`.assess/assessment/stride-table.md` — a table of STRIDE category, element,
and potential risk per row. Blocks with a clear error (`elements_missing`)
if `/assess.review` hasn't run yet, instead of producing an empty or
guessed table.

**Skill**: `assess-stride` — drafts findings per element/category,
validates every `element_id` actually exists in `elements.md` and every
category is a real STRIDE category before calling the script.

**Scripts**: `assess-stride.sh` / `assess_stride.py` / `Assess-Stride.ps1`.

```bash
assess stride --project-root . \
  --finding "E-1|Spoofing|Attacker impersonates the payment gateway" \
  --finding "E-1|Tampering|Request payload altered in transit"
```

```text
/assess.stride
```

## How it works: skills + scripts

Every `/assess.*` skill is a thin wrapper — it interprets your input,
drafts a structured result, validates that draft against a documented
schema, and then calls a script. **Skills never touch `.assess/` directly.**
This is the load-bearing design decision behind the whole tool:

- **LLM output is a data source, never a control-flow decision maker.**
  The script layer is 100% deterministic — same inputs, same output, every
  time — regardless of what a model produced upstream. If a skill's
  drafted output doesn't validate, it never reaches the filesystem.
- **Every command works from three interchangeable runtimes** (Bash,
  PowerShell, Python) with one shared JSON contract
  (`specs/001-base/contracts/cli-commands.md`), so the tool doesn't depend
  on any single shell/interpreter being available, and doesn't depend on
  Claude Code specifically either — the scripts run standalone.
- **Every mutating command writes one audit-log entry**
  (`.assess/memory/log.jsonl`) — command, runtime, result, artifact path —
  whether it succeeded, was blocked by a precondition, or errored. The
  installed `assess` CLI dispatches to the exact same script functions, so
  there's no separate logging path to drift out of sync.

See [.specify/memory/constitution.md](.specify/memory/constitution.md) for
the full governing principles (Security by Default, Deterministic
Execution Around Probabilistic Output, Provider Independence, Transparent
and Auditable Behavior, Fail Safe/Recover Gracefully) this design answers
to.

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
