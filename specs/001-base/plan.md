# Implementation Plan: Assess Kit CLI Workflow

**Branch**: `001-assess-cli-workflow` | **Date**: 2026-07-22 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assess-cli-workflow/spec.md`

## Summary

A CLI-first security-assessment tool built as a **skills + scripts** split: a
thin Claude Code skill layer (`.claude/skills/assess-*`) owns natural-language
interaction and LLM orchestration, while all local, deterministic work —
scaffolding `.assess/`, reading/writing artifacts, validating structure,
consolidating elements — is done by standalone scripts that ship in three
parallel runtimes (Bash, PowerShell, Python) so the same command works
regardless of the host OS or shell available to Claude Code. Skills never
manipulate the filesystem directly; they call a script and pass its
structured output back into the LLM's context. This keeps the LLM's role
confined to interpretation/generation (per constitution Principle II) and
keeps the tool provider-independent (Principle III), since a future non-Claude
integration only needs a new skill/agent-mapping layer, not new scripts.

## Technical Context

**Language/Version**: Bash 4+ (POSIX-leaning), PowerShell 5.1+ (Windows
built-in) / 7+ (cross-platform), Python 3.11+ — three parallel implementations
of the same script set, selected by the invoking skill based on the host
environment recorded at `init` time.

**Primary Dependencies**: None beyond each runtime's standard library/built-in
cmdlets (no pip/npm/module installs required) to keep the scripts runnable on
a bare OS install; Claude Code's skill/agent runtime for the LLM orchestration
layer.

**Storage**: Local filesystem only — the `.assess/` directory tree (structured
Markdown + JSON artifacts). No database, no remote service.

**Testing**: Bash — `bats`; PowerShell — `Pester`; Python — `pytest`. A
cross-runtime parity test suite runs the same scenario through all three
implementations and asserts equivalent output/exit codes/artifact contents.

**Target Platform**: Cross-platform CLI invoked by Claude Code (or directly by
a user) on Linux, macOS, and Windows.

**Project Type**: Single project — CLI/skill package. No frontend/backend
split.

**Performance Goals**: No high-throughput requirement; scaffolding and
artifact-write operations MUST complete in under 2 seconds each so the
end-to-end init→provider-select flow stays within SC-001's 5-minute budget
(dominated by user think-time, not compute).

**Constraints**: Zero required third-party runtime dependencies beyond the
three script interpreters themselves (assumed present or documented as a
prerequisite); the Bash, PowerShell, and Python implementation of a given
operation MUST be behaviorally equivalent (same inputs → same artifacts, same
exit-code semantics) — this parity is a first-class constraint, not a nice
to have.

**Scale/Scope**: Single local assessment per initialized project (per spec
Assumptions); no concurrent multi-process/multi-user access needs to be
supported for this feature.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Security by Default** — PASS. Scripts treat all ingested content
  (diagram files, definition text) as untrusted: paths are validated and
  constrained to within the project's `.assess/` tree before any read/write;
  no script ever writes a secret/API key into a committed file — provider
  credentials are read from the environment/OS credential store only, never
  persisted into `.assess/`. Destructive paths (re-init over existing data)
  require explicit confirmation per FR-002.
- **II. Deterministic Execution Around Probabilistic Output** — PASS by
  construction: the script layer performs only deterministic filesystem
  operations (scaffold, save, consolidate, validate-exists) and never
  interprets or branches on LLM-generated text itself. All LLM interpretation
  happens in the skill layer, which MUST validate LLM output (e.g. STRIDE
  table shape) against a fixed schema before a script persists it — see
  `contracts/`.
- **III. Provider (LLM) Independence** — PASS by design: `.claude/skills/`
  is one *provider mapping* on top of a provider-agnostic script layer. Adding
  a second provider means adding a new mapping directory (e.g. a future
  `.other-llm/`) that calls the same scripts — no script changes required.
  This directly satisfies FR-005/FR-006 and SC-005.
- **IV. Transparent and Auditable Behavior** — PASS. Every script that
  mutates `.assess/` state appends a structured entry to
  `.assess/memory/log.jsonl` (command, timestamp, inputs, resulting artifact
  path) so any assessment's history can be reconstructed. Flagged open
  questions (FR-009) and unresolved-question warnings (FR-012) are persisted,
  not just printed transiently.
- **V. Fail Safe, Recover Gracefully** — PASS. Scripts use explicit,
  documented exit codes (see `contracts/cli-commands.md`) and never leave a
  partial artifact in place of a prior good one (write-to-temp-then-rename).
  Missing prerequisites (uninitialized project, provider not selected,
  `elements.md` absent for `/assess.stride`) produce a specific error code and
  human-readable message rather than a stack trace, per FR-014/FR-015 and the
  spec's Edge Cases.

No violations requiring Complexity Tracking at this stage.

## Project Structure

### Documentation (this feature)

```text
specs/001-assess-cli-workflow/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md         # Phase 1 output (/speckit-plan command)
├── quickstart.md         # Phase 1 output (/speckit-plan command)
├── contracts/             # Phase 1 output (/speckit-plan command)
└── tasks.md              # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
scripts/
├── bash/
│   ├── common.sh              # shared helpers: path validation, .assess lookup, log.jsonl append
│   ├── assess-init.sh
│   ├── assess-provider-select.sh
│   ├── assess-define.sh
│   ├── assess-diagram.sh
│   ├── assess-review.sh
│   └── assess-stride.sh
├── powershell/
│   ├── Common.psm1
│   ├── Assess-Init.ps1
│   ├── Assess-ProviderSelect.ps1
│   ├── Assess-Define.ps1
│   ├── Assess-Diagram.ps1
│   ├── Assess-Review.ps1
│   └── Assess-Stride.ps1
└── python/
    ├── assess_common.py
    ├── assess_init.py
    ├── assess_provider_select.py
    ├── assess_define.py
    ├── assess_diagram.py
    ├── assess_review.py
    └── assess_stride.py

templates/
├── assess-directory/           # skeleton content copied into .assess/ on init
│   ├── integrations/
│   ├── memory/
│   ├── scripts/                # runtime copy of scripts/{bash,powershell,python} for the initialized project
│   ├── templates/               # artifact templates (definition.md, elements.md, stride-table.md)
│   └── workflows/
└── provider-mappings/
    └── claude/                  # SKILL.md templates copied into .claude/skills/assess-*/ on provider select

.claude/skills/                  # this tool's own skill layer (thin wrappers calling scripts/)
├── assess-constitution/SKILL.md
├── assess-define/SKILL.md
├── assess-diagram/SKILL.md
├── assess-review/SKILL.md
└── assess-stride/SKILL.md

tests/
├── contract/                    # per-script CLI contract tests (exit codes, output shape)
├── integration/                 # full init -> define -> diagram -> review -> stride flow, once per runtime
└── unit/                        # helper-function tests (path validation, log append, etc.)
```

**Structure Decision**: Single project (Option 1). The three script runtimes
live side by side under `scripts/`, mirrored 1:1 by operation so parity is
easy to audit. `.claude/skills/` holds only the Claude-Code-specific
provider mapping (thin prompt/orchestration files); the `templates/`
directory is what actually gets copied into a target project's `.assess/`
and `.claude/` on `init`/provider-select, keeping the "installer" content
separate from this repo's own tooling.

## Complexity Tracking

*No Constitution Check violations — this section intentionally left empty.*
