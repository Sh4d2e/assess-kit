# Phase 1 Data Model: Assess Kit CLI Workflow

All entities are file-backed (no database). Each entity below names its
on-disk representation under the initialized project's `.assess/` directory.

## Project (implicit root)

Represents an initialized project. Not a file itself — the presence of
`.assess/` at a directory *is* the signal that a Project exists there.

| Field | Type | Notes |
|---|---|---|
| root_path | path | Directory containing `.assess/` |
| initialized_at | timestamp | Recorded in `.assess/memory/log.jsonl` on init |

## LLM Provider Configuration

**File**: `.assess/integrations/provider.json`

| Field | Type | Notes |
|---|---|---|
| provider_id | string | Currently only `"claude-code"` is valid (FR-004) |
| selected_at | timestamp | When the provider was chosen |
| skill_mapping_path | path | Path to the created provider directory, e.g. `.claude/` |

**Validation rules**:
- `provider_id` MUST be a member of the supported-provider allow-list;
  unsupported values are rejected before this file is written (FR-004).
- File MUST NOT contain credentials/secrets (constitution Principle I;
  Research Item 5).

**State transitions**: `unset → selected`. Re-running provider selection with
a new supported provider overwrites `provider_id`/`skill_mapping_path` but
MUST NOT delete prior assessment content (definitions/diagrams/elements/
stride tables) — those are provider-agnostic (SC-005).

## Governing Principles (Constitution)

**File**: `.assess/memory/constitution.md`

| Field | Type | Notes |
|---|---|---|
| principles | Markdown sections | Free-form, created/updated via `/assess.constitution` |
| version | string | Semantic version, incremented on amendment |
| last_amended_at | timestamp | |

**Validation rules**: Updating this file MUST NOT delete or silently
invalidate existing `Definition`, `Diagram`, `Element`, or `STRIDE Finding`
records; per the spec's Edge Cases, the assessor is informed which downstream
artifacts may need re-review after an amendment.

## Assessment

**Directory**: `.assess/assessment/` (single active assessment per project,
per spec Assumptions)

Logical container tying together one Definition, zero or more Diagrams, at
most one `elements.md`, and at most one STRIDE table. Not a single file —
represented by the presence of its child artifacts below.

## Definition

**File**: `.assess/assessment/definition.md`

| Field | Type | Notes |
|---|---|---|
| description | text | Free-text system description (FR-008) |
| frameworks | list[string] | Named compliance frameworks, e.g. PCI, ISO-27001, SOC2 |
| open_questions | list[OpenQuestion] | Flagged gaps (FR-009) |
| updated_at | timestamp | |

### OpenQuestion (nested within Definition)

| Field | Type | Notes |
|---|---|---|
| id | string | Stable identifier for reference from later stages |
| question | text | The specific gap being flagged |
| status | enum(`open`, `resolved`) | |
| answer | text \| null | Populated when status becomes `resolved` |

**Validation rules**: `status` MUST start `open` when a question is created
by `/assess.define`'s analysis and can only move to `resolved` when an
`answer` is supplied (FR-009). A Definition with any `open` question is still
usable downstream but MUST surface a warning (FR-012, SC-003).

## Diagram

**Files**: `.assess/assessment/diagrams/<diagram-id>.*` (source file) +
an entry in `.assess/assessment/diagrams/index.json`

| Field | Type | Notes |
|---|---|---|
| diagram_id | string | Stable identifier |
| source_filename | string | Original filename as submitted |
| diagram_type | enum(`network`, `dataflow`, `architecture`, `other`) | Best-effort classification |
| format | enum(`text`, `image`) | Per Research Item 4 |
| status | enum(`accepted`, `failed`) | |
| failure_reason | text \| null | Populated when `status = failed` |
| added_at | timestamp | |

**Validation rules**: A `failed` diagram MUST NOT remove or affect previously
`accepted` diagrams in the index (spec Edge Cases, User Story 3 Acceptance
Scenario 2).

## Element

**Represented within**: `.assess/assessment/elements.md` (one entity per
list item/table row; no separate per-element file)

| Field | Type | Notes |
|---|---|---|
| element_id | string | Stable identifier, referenced by STRIDE Findings |
| name | string | |
| description | text | |
| source | enum(`definition`, `diagram`) + reference | Traces back to Definition or a specific Diagram (SC-004) |

**Validation rules**: `elements.md` generation (FR-011) MUST only be produced
from an existing Definition (Diagrams optional); each Element MUST carry a
traceable `source` reference (SC-004).

## STRIDE Finding

**Represented within**: `.assess/assessment/stride-table.md` (table rows)

| Field | Type | Notes |
|---|---|---|
| element_id | string | Foreign reference to an Element in `elements.md` |
| stride_category | enum(`Spoofing`, `Tampering`, `Repudiation`, `Information Disclosure`, `Denial of Service`, `Elevation of Privilege`) | |
| potential_risk | text | |
| notes | text \| null | Additional context (the "ETC" from the source request) |

**Validation rules**: Generation (FR-013) MUST be blocked with a clear error
if `elements.md` does not exist yet (FR-014). Every row's `element_id` MUST
resolve to a real entry in `elements.md` (SC-004).

## Audit Log Entry

**File**: `.assess/memory/log.jsonl` (append-only, one JSON object per line)

| Field | Type | Notes |
|---|---|---|
| timestamp | timestamp | |
| command | string | e.g. `assess.define`, `assess.stride` |
| runtime | enum(`bash`, `powershell`, `python`) | Which script implementation ran |
| inputs_summary | object | Non-secret summary of inputs (constitution Principle IV) |
| result | enum(`success`, `blocked`, `error`) | |
| artifact_path | path \| null | What was written, if anything |

**Validation rules**: Every script that mutates `.assess/` state MUST append
exactly one entry per invocation, including blocked/error outcomes — this is
the mechanism satisfying constitution Principle IV end-to-end.

## Relationships

```text
Project 1──1 LLM Provider Configuration
Project 1──1 Governing Principles (Constitution)
Project 1──1 Assessment (per spec Assumptions: single active assessment)
Assessment 1──1 Definition
Assessment 1──* Diagram
Definition 1──* OpenQuestion
Assessment 1──1 elements.md (0..* Element)
Element    1──* STRIDE Finding
Project    1──* Audit Log Entry
```
