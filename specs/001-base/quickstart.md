# Quickstart: Assess Kit CLI Workflow

Validates the end-to-end flow described in User Stories 1–5
([spec.md](./spec.md)). Run once per script runtime (Bash, PowerShell,
Python) against a scratch directory to confirm parity.

## Prerequisites

- A scratch project directory, empty of any `.assess` or `.claude` folder.
- The `scripts/<runtime>/` implementations available on `PATH` or invoked by
  relative path.
- Claude Code available if validating through the skill layer
  (`.claude/skills/assess-*`) rather than calling scripts directly.

## 1. Initialize the project (User Story 1)

```bash
cd /path/to/scratch-project
scripts/bash/assess-init.sh --project-root .
```

**Expected**: exit code `0`; `.assess/` created with `integrations/`,
`memory/`, `scripts/`, `templates/`, `workflows/` (FR-001). Re-running the
same command returns exit code `2` with `reason: already_initialized`
(FR-002) and does not delete anything.

## 2. Select the LLM provider (User Story 1)

```bash
scripts/bash/assess-provider-select.sh --project-root . --provider claude-code
```

**Expected**: exit code `0`; `.claude/` created in the project root
containing the skill mapping for each core command (FR-006). Attempting
`--provider some-other-llm` returns exit code `2` with
`reason: unsupported_provider` and the supported-provider list (FR-004).

## 3. Define the system under assessment (User Story 2)

```bash
scripts/bash/assess-define.sh --project-root . \
  --description "Customer payment API, PCI-DSS scoped, backed by a managed Postgres instance and a public REST gateway." \
  --framework PCI-DSS
```

**Expected**: exit code `0`; `.assess/assessment/definition.md` created; any
gaps the analysis found come back as `open_questions` in the JSON output
(FR-009). Resolve one with:

```bash
scripts/bash/assess-define.sh --project-root . --answer OQ-1="Data is retained for 7 years per PCI requirement."
```

**Expected**: `OQ-1` status flips to `resolved` in `definition.md`.

## 4. Submit a supporting diagram (User Story 3, optional)

```bash
scripts/bash/assess-diagram.sh --project-root . --file ./network-diagram.mmd --type network
```

**Expected**: exit code `0`; diagram stored under
`.assess/assessment/diagrams/`, entry added to `diagrams/index.json` with
`status: accepted`.

## 5. Review and consolidate elements (User Story 4)

```bash
scripts/bash/assess-review.sh --project-root .
```

**Expected**: exit code `0`; `.assess/assessment/elements.md` created listing
elements traceable to the definition and/or diagram (SC-004). If any open
question from step 3 remains unresolved, the JSON output includes a
`warnings` entry of type `unresolved_open_questions` (FR-012, SC-003).

## 6. Map elements to STRIDE (User Story 5)

```bash
scripts/bash/assess-stride.sh --project-root .
```

**Expected**: exit code `0`; `.assess/assessment/stride-table.md` created
with one or more rows per element, each carrying a STRIDE category, element
reference, and potential risk (FR-013). Running this command *before* step 5
must instead return exit code `2` with `reason: elements_missing` (FR-014).

## 7. Confirm the audit trail (constitution Principle IV)

```bash
cat .assess/memory/log.jsonl
```

**Expected**: one JSON line per command run above, in order, each with
`command`, `runtime`, `result`, and (where applicable) `artifact_path`.

## 8. Repeat for PowerShell and Python

Re-run steps 1–7 in a fresh scratch directory using
`scripts/powershell/Assess-*.ps1` and then again with
`scripts/python/assess_*.py`. All JSON `result`/`reason` values and all
generated Markdown/JSON artifact contents must match the Bash run
(modulo timestamps) — this is the parity contract from
`contracts/cli-commands.md`.
