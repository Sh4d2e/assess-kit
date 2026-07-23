# Phase 0 Research: Assess Kit CLI Workflow

All Technical Context items were either specified directly by the user
(script languages, skills+scripts split) or have an industry-standard default
with no meaningful ambiguity; no `NEEDS CLARIFICATION` markers remain. This
document records the reasoning behind each non-obvious choice.

## 1. Skill-calls-script boundary

**Decision**: Every `.claude/skills/assess-*/SKILL.md` is a thin
orchestration layer: it interprets user intent and LLM output, but every
filesystem read/write goes through a call to a script in `scripts/{bash,
powershell,python}/`. Skills never write files directly.

**Rationale**: This is the direct mechanism for constitution Principle II
(Deterministic Execution Around Probabilistic Output) — if a skill could
write `.assess` state directly based on LLM reasoning alone, there would be
no deterministic checkpoint between "the LLM produced text" and "the system
persisted state." Routing through a script gives every mutation a single,
testable, non-probabilistic chokepoint. It also directly enables Principle
III (Provider Independence): the scripts have zero knowledge of which LLM
called them, so a second provider only needs a new thin mapping layer.

**Alternatives considered**:
- *Skills write files directly via the LLM's own tool calls* — rejected:
  couples persistence logic to whichever provider's tool-calling conventions
  are in use, and removes the deterministic validation checkpoint.
  Discoverable only by inconsistent behavior across providers later, so it
  fails fast under this design instead.
- *A single compiled CLI binary (Go/Rust) instead of three script sets* —
  rejected per explicit user direction: scripts must be available in Bash,
  PowerShell, and Python so the tool works on any machine Claude Code runs
  on without a build/install step.

## 2. Three-runtime parity strategy

**Decision**: Each operation (`init`, `provider-select`, `define`, `diagram`,
`review`, `stride`) is implemented once per runtime with an identical CLI
contract (same flags, same stdout/stderr shape, same exit codes — see
`contracts/cli-commands.md`), verified by a shared contract-test scenario
matrix run against all three.

**Rationale**: The spec's Provider Independence requirement is about LLM
providers, but the user's follow-up direction extends the same
"interchangeable component" principle to the OS/shell layer: a Windows-only
user on PowerShell must get the same guarantees as a Linux user on Bash. A
shared contract plus parity tests is the standard way to keep N
implementations honest without forcing them to share code across languages
that don't interoperate at runtime.

**Alternatives considered**:
- *Python only, shelled out to from Bash/PowerShell wrappers* — rejected:
  reintroduces a hard dependency on a Python install even for users who only
  have Bash or PowerShell available, which defeats the "any computer
  architecture" requirement from the user's direction.
- *Loose parity ("close enough" behavior per runtime)* — rejected: silent
  behavioral drift between runtimes is exactly the kind of untraceable
  divergence constitution Principle IV (Transparent and Auditable Behavior)
  prohibits.

## 3. Local artifact storage format

**Decision**: `.assess/` artifacts are stored as plain Markdown (for
human-authored/human-read content like `definition.md`, `elements.md`,
`stride-table.md`) and JSON/JSONL for structured/machine-consumed records
(`memory/log.jsonl`, provider configuration).

**Rationale**: Matches the pattern already established by this repository's
own `.specify/` tooling (Markdown artifacts + JSON state files), keeps
everything diffable and reviewable in plain text, and requires no database
dependency — consistent with the "Storage: local filesystem only" Technical
Context decision.

**Alternatives considered**:
- *SQLite for structured state* — rejected: adds a binary dependency not
  guaranteed present across all three target runtimes without an extra
  install step, for no benefit at this scale (single assessment per
  project).

## 4. Diagram ingestion format

**Decision**: `/assess.diagram` accepts diagram content as text-based
representations (e.g. Mermaid, PlantUML, or plain structured text
descriptions) submitted alongside or instead of image files; image files are
stored as opaque attachments referenced from the assessment but are not
parsed by the script layer — any visual interpretation happens in the skill
layer via the LLM's native multimodal capability, if supported.

**Rationale**: Keeps the deterministic script layer's job simple and
testable (store + validate a file exists and is within size/path bounds)
without requiring image-parsing logic anywhere in the deterministic layer,
consistent with Principle II. This is a reasonable default absent a specific
format mandate from the user.

**Alternatives considered**:
- *Scripts perform OCR/image-to-text extraction* — rejected: pulls
  probabilistic interpretation work into the "deterministic" script layer,
  violating the skill/script boundary from Research Item 1.

## 5. Provider credential handling

**Decision**: LLM provider credentials (if any are required beyond the host
Claude Code session's own auth) are read from environment variables or the
OS-native credential store at call time; never written into `.assess/` or any
file tracked by the project.

**Rationale**: Direct application of constitution Principle I (Security by
Default) — secrets must never be committed or logged. Claude Code itself
already manages its own authentication, so for the initial "Claude Code only"
provider this is largely a non-issue, but the pattern is set now so future
providers don't introduce an exception.

**Alternatives considered**:
- *Store provider API key in `.assess/integrations/`* — rejected outright by
  the constitution's Security principle.

## Output

All items resolved; no `NEEDS CLARIFICATION` markers remain in Technical
Context.
