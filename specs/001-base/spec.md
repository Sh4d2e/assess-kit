# Feature Specification: Assess Kit CLI Workflow

**Feature Branch**: `001-assess-cli-workflow`

**Created**: 2026-07-22

**Status**: Draft

**Input**: User description: "Build a CLI based application that ingests text descriptions of software architecture, network diagrams, dataflows, and Vulnerability data in form of CSV. ALL components of this application MUST always be modular and interchangable. Upon launching the app, the user should have to 'init' the root directory of their project, this should create a (.assess) folder in the directory. This directory contains information about integrations, memory, scripts, templates and workflows. The user should then have to select which LLM they intend to use, for now only claude code is supported (more added later). After selecting the LLM, a directory is also created in the root of the project i.e. .claude. This directory will contain the mapping of skills for the chosen LLM. Core commands: /assess.constitution, /assess.define, /assess.diagram, /assess.review, /assess.stride."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Initialize Project and Select LLM Provider (Priority: P1)

A security assessor starts a new architecture risk assessment. They run the init
command in their project's root directory, which scaffolds a local `.assess`
directory (holding integrations, memory, scripts, templates, and workflows) and
then prompts them to choose which LLM provider will power the assessment. Once
chosen, a provider-specific directory (e.g. `.claude`) is created containing the
skill mappings needed for that provider to run the assess commands.

**Why this priority**: Nothing else in the tool functions without a scaffolded
`.assess` directory and a selected, configured LLM provider. This is the
foundational step every other story depends on.

**Independent Test**: Can be fully tested by running the init command in an empty
directory, selecting a supported provider, and verifying that `.assess` and the
provider directory exist with the expected subfolders/files — independent of any
assessment content being created yet.

**Acceptance Scenarios**:

1. **Given** an empty project directory, **When** the user runs the init command,
   **Then** a `.assess` directory is created containing `integrations`, `memory`,
   `scripts`, `templates`, and `workflows` subfolders.
2. **Given** an initialized `.assess` directory with no provider selected yet,
   **When** the user selects "Claude Code" as their LLM provider, **Then** a
   `.claude` directory is created in the project root containing the skill
   mapping for each core assess command.
3. **Given** an initialized project, **When** the user attempts to select an LLM
   provider other than the currently supported one, **Then** the system rejects
   the selection and lists the currently supported provider(s).
4. **Given** a project that has already been initialized, **When** the user runs
   the init command again, **Then** the system does not overwrite existing
   assessment data and informs the user the project is already initialized.

---

### User Story 2 - Define the System Under Assessment (Priority: P2)

An assessor describes, in free text, the software and/or system(s) being
assessed — including any compliance frameworks it is scoped under (e.g. PCI,
ISO-27001, SOC2). The system captures this definition and flags any open
questions it could not resolve on its own, so the assessor can answer them
before the assessment is finalized.

**Why this priority**: The system definition is the primary raw input every
downstream stage (diagrams, review, STRIDE mapping) builds on. It is the first
piece of assessment content created after setup.

**Independent Test**: Can be fully tested by submitting a text description of a
system and verifying a saved definition artifact is produced, with any
ambiguous or missing details surfaced as flagged, answerable questions.

**Acceptance Scenarios**:

1. **Given** an initialized project, **When** the user submits a text
   description of the system being assessed, **Then** the description is saved
   as part of the assessment and any named compliance frameworks are recorded.
2. **Given** a system description that omits information needed for a complete
   assessment, **When** the definition is processed, **Then** the gaps are
   recorded as flagged open questions rather than silently guessed.
3. **Given** a definition with flagged open questions, **When** the assessor
   supplies answers, **Then** the flagged questions are marked resolved and the
   definition is updated accordingly.

---

### User Story 3 - Submit Supporting Diagrams (Priority: P3)

An assessor supplies existing network diagrams, dataflow diagrams, or other
architecture diagrams to supplement the text-based system definition.

**Why this priority**: Diagrams enrich the definition but are not required to
begin an assessment — text descriptions alone can carry a baseline assessment
forward, so this capability is valuable but not blocking.

**Independent Test**: Can be fully tested by submitting a diagram on its own and
verifying it is stored and associated with the current assessment, retrievable
in the review stage.

**Acceptance Scenarios**:

1. **Given** an initialized project with an existing system definition, **When**
   the user submits a diagram, **Then** the diagram is stored and linked to the
   current assessment.
2. **Given** a diagram submission, **When** the diagram cannot be interpreted,
   **Then** the user is informed which diagram failed and why, without
   discarding previously accepted diagrams.

---

### User Story 4 - Review and Consolidate Elements (Priority: P4)

An assessor generates a consolidated list of assessment elements — pulled from
both the text definition and any submitted diagrams — into a single elements
document that becomes the basis for threat modeling.

**Why this priority**: Consolidation depends on definition (and optionally
diagram) content already existing, and is a prerequisite for STRIDE mapping.

**Independent Test**: Can be fully tested by running the review step against an
assessment that has a definition (with or without diagrams) and verifying an
`elements.md` file is produced listing the identified elements.

**Acceptance Scenarios**:

1. **Given** an assessment with a completed definition, **When** the user runs
   the review step, **Then** an `elements.md` file is created listing every
   element identified from the definition (and diagrams, if present).
2. **Given** an assessment whose definition still has unresolved flagged
   questions, **When** the user runs the review step, **Then** the system warns
   the assessor about the unresolved questions before producing `elements.md`.

---

### User Story 5 - Map Elements to STRIDE (Priority: P5)

An assessor maps the consolidated elements to the STRIDE threat modeling
methodology, producing a table of potential risks per element and STRIDE
category.

**Why this priority**: This is the final analytical output of the assessment
workflow and depends on `elements.md` already existing from the review stage.

**Independent Test**: Can be fully tested by running the STRIDE mapping step
against an existing `elements.md` and verifying a table is produced containing,
at minimum, STRIDE category, element, and potential risk for each finding.

**Acceptance Scenarios**:

1. **Given** an assessment with a completed `elements.md`, **When** the user
   runs the STRIDE mapping step, **Then** a table is produced with one or more
   rows per element, each row identifying the STRIDE category, the element, and
   the potential risk.
2. **Given** an assessment where `elements.md` does not yet exist, **When** the
   user attempts to run the STRIDE mapping step, **Then** the system blocks the
   action and instructs the user to complete the review step first.

---

### Edge Cases

- What happens when the user runs a command (define, diagram, review, stride)
  before the project has been initialized? The system MUST block the action and
  instruct the user to run init first.
- What happens when the user attempts to change the assessment's governing
  principles (constitution) after later stages already exist? The system MUST
  allow the update but MUST NOT silently invalidate already-produced downstream
  artifacts — the assessor is informed which artifacts may need review.
- How does the system handle a diagram submission in a format it cannot parse
  at all? The failure is reported per-diagram without discarding the rest of
  the assessment.
- What happens if the assessor never answers flagged open questions from the
  definition stage? Downstream stages may proceed but MUST carry forward a
  visible warning that unresolved questions remain.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide an init command that scaffolds a
  `.assess` directory in the current project root, containing at minimum:
  `integrations`, `memory`, `scripts`, `templates`, and `workflows`.
- **FR-002**: The system MUST NOT overwrite or discard existing assessment data
  when init is run against an already-initialized project; it MUST inform the
  user the project is already initialized.
- **FR-003**: After `.assess` is created, the system MUST require the user to
  select an LLM provider before any assessment content can be created.
- **FR-004**: The system MUST currently support "Claude Code" as the only
  selectable LLM provider and MUST reject any other selection with a message
  listing the currently supported provider(s).
- **FR-005**: The system MUST be built so that additional LLM providers can be
  added later without changing the core assessment workflow (constitution
  Principle III: Provider Independence).
- **FR-006**: Upon selecting a supported LLM provider, the system MUST create a
  provider-specific directory in the project root (e.g. `.claude` for Claude
  Code) containing the mapping of each core assess command to that provider's
  skill/agent format.
- **FR-007**: The system MUST provide a command (`/assess.constitution`) to
  create or update the assessment's governing principles.
- **FR-008**: The system MUST provide a command (`/assess.define`) that accepts
  a free-text description of the system(s) under assessment, including any
  named compliance frameworks (e.g. PCI, ISO-27001, SOC2).
- **FR-009**: The `/assess.define` command MUST flag any information gaps it
  identifies as open questions rather than silently guessing, and MUST allow
  the assessor to supply answers that resolve those flagged questions before
  the review stage.
- **FR-010**: The system MUST provide a command (`/assess.diagram`) that accepts
  existing architecture, network, and dataflow diagrams and associates them
  with the current assessment.
- **FR-011**: The system MUST provide a command (`/assess.review`) that
  consolidates elements identified from the define and diagram stages into a
  single `elements.md` file.
- **FR-012**: The `/assess.review` command MUST warn the assessor when
  unresolved flagged questions remain from the define stage, rather than
  silently omitting that context.
- **FR-013**: The system MUST provide a command (`/assess.stride`) that maps
  elements from `elements.md` to the STRIDE methodology, producing a table that
  includes, at minimum, the STRIDE category, the element, and the potential
  risk for each row.
- **FR-014**: The `/assess.stride` command MUST block execution and instruct the
  user to run `/assess.review` first if `elements.md` does not yet exist.
- **FR-015**: The system MUST block define, diagram, review, and STRIDE
  commands from running until the project has been initialized and a provider
  has been selected.
- **FR-016**: All components of the system (ingestion, provider integration,
  storage, command handling) MUST be modular and interchangeable, so that a
  component can be replaced without requiring changes to unrelated components.
- **FR-017**: The system MUST persist assessment artifacts (definition,
  diagrams, elements list, STRIDE table) locally within the initialized project
  structure so they can be revisited across sessions.

### Key Entities

- **Assessment**: The overall unit of work for evaluating a system's
  architecture; ties together a definition, submitted diagrams, an elements
  list, and a STRIDE mapping.
- **Definition**: The free-text description of the system(s) under assessment,
  including named compliance frameworks and any flagged open questions with
  their resolution state.
- **Diagram**: A submitted architecture, network, or dataflow diagram
  associated with an assessment.
- **Element**: A discrete architectural component, data flow, or boundary
  identified from the definition and/or diagrams, consolidated into
  `elements.md`.
- **STRIDE Finding**: A row mapping one element to a STRIDE category with its
  associated potential risk.
- **LLM Provider Configuration**: The record of which LLM provider is selected
  for a project and the provider-specific skill mapping directory created for
  it.
- **Governing Principles (Constitution)**: The assessment-level rules created
  or updated via `/assess.constitution` that guide how later stages behave.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new user can go from an uninitialized project directory to a
  fully scaffolded, provider-configured project in under 5 minutes.
- **SC-002**: An assessor can produce a complete `elements.md` from a system
  definition alone (no diagrams) without needing to manually edit generated
  files.
- **SC-003**: 100% of flagged open questions from the define stage are visibly
  surfaced to the assessor before the STRIDE mapping stage is reached.
- **SC-004**: Every row in a generated STRIDE table can be traced back to a
  specific element in `elements.md` and a specific source (definition text or
  a submitted diagram).
- **SC-005**: Switching or adding a new LLM provider requires no changes to
  previously created assessment content (definitions, diagrams, elements,
  STRIDE tables) for an existing project.

## Assumptions

- Vulnerability CSV ingestion and direct-tool vulnerability integration are
  explicitly called out as future additions (severity scoring and
  vulnerability-to-STRIDE mapping) and are therefore out of scope for this
  feature; only text definitions and diagrams are ingested by the commands
  specified here.
- Diagram and definition content is processed by the assessor's selected LLM
  provider as part of normal command execution; per the project constitution's
  Security principle, no diagram or definition content is sent anywhere other
  than the explicitly selected provider.
- `elements.md` and other generated artifacts are stored within the local
  `.assess` project structure rather than a remote service.
- Only one assessment is assumed active per initialized project for this
  feature; multi-assessment support within a single project is not addressed
  here.
- Re-running `/assess.constitution` after later-stage artifacts exist is
  allowed but does not automatically regenerate those artifacts.
