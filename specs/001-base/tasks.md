---

description: "Task list for Assess Kit CLI Workflow implementation"
---

# Tasks: Assess Kit CLI Workflow

**Input**: Design documents from `/specs/001-assess-cli-workflow/`

**Prerequisites**: [plan.md](./plan.md) (required), [spec.md](./spec.md) (required for user stories), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/cli-commands.md](./contracts/cli-commands.md), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's Constitution Check and "Development Workflow &
Quality Gates" make deterministic-behavior tests and cross-runtime parity a
first-class, non-optional design constraint (not just a nice-to-have) — parity
across Bash/PowerShell/Python can only be verified with tests, so contract and
integration tests are generated alongside implementation tasks.

**Organization**: Tasks are grouped by user story per [spec.md](./spec.md).
Note: `/assess.constitution` (FR-007) has no dedicated user story in spec.md —
it is foundational governance content with no independent acceptance
scenario of its own, so its tasks live in Phase 2 (Foundational) without a
`[Story]` label, matching this project's own bootstrap pattern
(`/speckit-constitution` before `/speckit-specify`).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US5)
- Every task includes an exact file path

## Path Conventions

Single project (per [plan.md](./plan.md) Project Structure):
- `scripts/{bash,powershell,python}/` — the three parallel runtime implementations
- `templates/assess-directory/`, `templates/provider-mappings/claude/` — content copied into a target project's `.assess/`/`.claude/`
- `.claude/skills/` — this repo's own thin skill layer
- `tests/{contract,integration,unit}/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Repository scaffolding and tooling so implementation work can begin

- [X] T001 Create repository directory structure: `scripts/bash/`, `scripts/powershell/`, `scripts/python/`, `templates/assess-directory/{integrations,memory,scripts,templates,workflows}/`, `templates/provider-mappings/claude/`, `.claude/skills/`, `tests/{contract,integration,unit}/`
- [X] T002 [P] Configure Bash test runner (bats-core) for `tests/` per [research.md](./research.md) §2
- [X] T003 [P] Configure PowerShell test runner (Pester) for `tests/`
- [X] T004 [P] Configure Python test runner (pytest) via `pyproject.toml`/`pytest.ini` at repo root
- [X] T005 [P] Configure shell linting (shellcheck) and Python linting (ruff) for `scripts/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared helper libraries and the constitution command that every
user story's scripts depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 [P] Implement shared Bash helper library `scripts/bash/common.sh`: `--project-root` resolution, path-containment validation (no writes outside `.assess/`/`.claude/`), JSON-stdout emit helper, exit-code constants (0/1/2 per [contracts/cli-commands.md](./contracts/cli-commands.md)), `log.jsonl` append function, atomic-write helper (write-to-temp-then-rename, used by every artifact-writing script per constitution Principle V)
- [X] T007 [P] Implement shared PowerShell helper module `scripts/powershell/Common.psm1` with the same functions as T006, including the atomic-write helper
- [X] T008 [P] Implement shared Python helper module `scripts/python/assess_common.py` with the same functions as T006, including the atomic-write helper
- [X] T009 [P] Unit tests for `common.sh` helpers (including the atomic-write helper leaves no partial file on interruption) in `tests/unit/bash/test_common.bats`
- [X] T010 [P] Unit tests for `Common.psm1` helpers (including the atomic-write helper) in `tests/unit/powershell/Common.Tests.ps1`
- [X] T011 [P] Unit tests for `assess_common.py` helpers (including the atomic-write helper) in `tests/unit/python/test_assess_common.py`
- [X] T012 Create shared contract-test fixture harness in `tests/contract/conftest.py`: builds a scratch project directory per test, invokes a given command across all three runtimes, and asserts parity per [contracts/cli-commands.md](./contracts/cli-commands.md) §Parity requirement
- [X] T013 [P] Implement `scripts/bash/assess-constitution.sh`: create/update `.assess/memory/constitution.md`, bump version, warn about potentially-affected downstream artifacts (spec Edge Cases), append `log.jsonl` entry
- [X] T014 [P] Implement `scripts/powershell/Assess-Constitution.ps1` with the same behavior as T013
- [X] T015 [P] Implement `scripts/python/assess_constitution.py` with the same behavior as T013
- [X] T016 [P] Author `constitution.md` starting template in `templates/assess-directory/templates/constitution.md`
- [X] T017 [P] Contract test for `assess-constitution` (all 3 runtimes, parity) in `tests/contract/test_assess_constitution.py`
- [X] T018 Author `assess-constitution` skill content in `templates/provider-mappings/claude/assess-constitution/SKILL.md` (thin wrapper calling the T013–T015 scripts per the skill/script boundary in [research.md](./research.md) §1)
- [X] T018a [P] Add LLM-output validation step to `assess-constitution` SKILL.md content per [contracts/skill-output-schemas.md](./contracts/skill-output-schemas.md) §assess-constitution (constitution Principle II — skill MUST validate before calling the script)

**Checkpoint**: Foundation ready — shared helpers, constitution command, and the contract-test harness exist; user story implementation can begin

---

## Phase 3: User Story 1 - Initialize Project and Select LLM Provider (Priority: P1) 🎯 MVP

**Goal**: An assessor can scaffold `.assess/`, select "Claude Code" as their
LLM provider, and get a `.claude/` skill-mapping directory created.

**Independent Test**: Run init in an empty directory, select the provider,
verify `.assess/` and `.claude/` exist with expected contents ([quickstart.md](./quickstart.md) steps 1–2) — independent of any assessment content.

### Tests for User Story 1

- [X] T019 [P] [US1] Contract test for `assess-init` (all 3 runtimes, parity, re-init blocked) in `tests/contract/test_assess_init.py`
- [X] T020 [P] [US1] Contract test for `assess-provider-select` (all 3 runtimes, parity, unsupported-provider blocked) in `tests/contract/test_assess_provider_select.py`
- [X] T021 [P] [US1] Integration test for the init → provider-select flow in `tests/integration/test_init_provider_flow.py`

### Implementation for User Story 1

- [X] T022 [P] [US1] Implement `scripts/bash/assess-init.sh`: scaffold `.assess/{integrations,memory,scripts,templates,workflows}`, block re-init without data loss (FR-002), append `log.jsonl` entry
- [X] T023 [P] [US1] Implement `scripts/powershell/Assess-Init.ps1` with the same behavior as T022
- [X] T024 [P] [US1] Implement `scripts/python/assess_init.py` with the same behavior as T022
- [X] T025 [P] [US1] Implement `scripts/bash/assess-provider-select.sh`: validate provider against the supported allow-list (FR-004), write `.assess/integrations/provider.json`, copy `templates/provider-mappings/claude-code/` into `.claude/skills/` (FR-006), append `log.jsonl` entry
- [X] T026 [P] [US1] Implement `scripts/powershell/Assess-ProviderSelect.ps1` with the same behavior as T025
- [X] T027 [P] [US1] Implement `scripts/python/assess_provider_select.py` with the same behavior as T025
- [X] T028 [US1] Author `.assess/` skeleton content in `templates/assess-directory/` (placeholder `integrations/`, `memory/`, `workflows/`; `scripts/` copy-source manifest referencing T006–T008, T013–T015 runtime scripts)
- [X] T029 [US1] Author `.claude/skills/` scaffold in `templates/provider-mappings/claude-code/` (stub `SKILL.md` for `assess-define`, `assess-diagram`, `assess-review`, `assess-stride`, alongside the `assess-constitution` skill from T018) so `assess-provider-select` (T025–T027) has a complete manifest to copy
- [X] T030 [US1] Define the shared supported-provider allow-list (currently `["claude-code"]`) as a single source of truth referenced identically by T025–T027 (`templates/provider-allow-list.json`; note: `templates/provider-mappings/claude/` was renamed to `templates/provider-mappings/claude-code/` during implementation so the provider id and its skill-mapping directory name match exactly)

**Checkpoint**: User Story 1 fully functional and independently testable — MVP demoable via [quickstart.md](./quickstart.md) steps 1–2

---

## Phase 4: User Story 2 - Define the System Under Assessment (Priority: P2)

**Goal**: An assessor can submit a free-text system definition (with
compliance frameworks) and get flagged open questions they can later answer.

**Independent Test**: Submit a text description, verify `definition.md` is
produced with any gaps recorded as open questions; supply an answer and
verify it resolves ([quickstart.md](./quickstart.md) step 3).

### Tests for User Story 2

- [X] T031 [P] [US2] Contract test for `assess-define` (all 3 runtimes, parity, open-question flagging and resolution) in `tests/contract/test_assess_define.py`
- [X] T032 [P] [US2] Integration test for the define + answer-resolution flow in `tests/integration/test_define_flow.py`

### Implementation for User Story 2

- [X] T033 [P] [US2] Implement `scripts/bash/assess-define.sh`: persist description + frameworks to `definition.md`, manage `OpenQuestion` entries (create as `open`, resolve via `--answer`), block if not initialized/provider not selected (FR-008, FR-009), append `log.jsonl` entry
- [X] T034 [P] [US2] Implement `scripts/powershell/Assess-Define.ps1` with the same behavior as T033
- [X] T035 [P] [US2] Implement `scripts/python/assess_define.py` with the same behavior as T033
- [X] T036 [US2] Author `definition.md` artifact template in `templates/assess-directory/templates/definition.md` per [data-model.md](./data-model.md) §Definition
- [X] T037 [US2] Author `assess-define` skill orchestration content in `templates/provider-mappings/claude-code/assess-define/SKILL.md` (LLM identifies frameworks/gaps from free text, then calls T033–T035 to persist)
- [X] T037a [P] [US2] Add LLM-output validation step to `assess-define` SKILL.md content per [contracts/skill-output-schemas.md](./contracts/skill-output-schemas.md) §assess-define (constitution Principle II)

**Checkpoint**: User Story 2 fully functional and independently testable — combined with US1, an assessor can init, select provider, and define a system end-to-end

---

## Phase 5: User Story 3 - Submit Supporting Diagrams (Priority: P3)

**Goal**: An assessor can submit diagrams that are stored and associated with
the current assessment, with per-diagram failures isolated.

**Independent Test**: Submit a diagram on its own, verify it is stored and
linked; submit an unparseable one and verify prior diagrams are unaffected
([quickstart.md](./quickstart.md) step 4).

### Tests for User Story 3

- [X] T038 [P] [US3] Contract test for `assess-diagram` (all 3 runtimes, parity, accepted vs. failed diagram handling, blocked when not initialized/no provider selected per FR-015) in `tests/contract/test_assess_diagram.py`
- [X] T039 [P] [US3] Integration test for the diagram accept/fail flow in `tests/integration/test_diagram_flow.py`

### Implementation for User Story 3

- [X] T040 [P] [US3] Implement `scripts/bash/assess-diagram.sh`: store submitted file under `.assess/assessment/diagrams/`, add an entry to `diagrams/index.json`, isolate per-diagram failures without discarding prior diagrams (FR-010, spec Edge Cases), block with `not_initialized`/`provider_not_selected` per FR-015, append `log.jsonl` entry
- [X] T041 [P] [US3] Implement `scripts/powershell/Assess-Diagram.ps1` with the same behavior as T040 (including FR-015 blocked cases)
- [X] T042 [P] [US3] Implement `scripts/python/assess_diagram.py` with the same behavior as T040 (including FR-015 blocked cases)
- [X] T043 [US3] Author `diagrams/index.json` schema in `templates/assess-directory/templates/diagrams-index.schema.json` per [data-model.md](./data-model.md) §Diagram
- [X] T044 [US3] Author `assess-diagram` skill orchestration content in `templates/provider-mappings/claude-code/assess-diagram/SKILL.md`

**Checkpoint**: User Story 3 fully functional and independently testable

---

## Phase 6: User Story 4 - Review and Consolidate Elements (Priority: P4)

**Goal**: An assessor can consolidate the definition and any diagrams into a
single traceable `elements.md`.

**Independent Test**: Run review against an assessment with a definition
(with/without diagrams), verify `elements.md` is produced with traceable
sources; verify a warning appears when open questions remain unresolved
([quickstart.md](./quickstart.md) step 5).

### Tests for User Story 4

- [X] T045 [P] [US4] Contract test for `assess-review` (all 3 runtimes, parity, blocked-without-definition, unresolved-question warning, blocked when not initialized/no provider selected per FR-015) in `tests/contract/test_assess_review.py`
- [X] T046 [P] [US4] Integration test for the review consolidation + warning flow in `tests/integration/test_review_flow.py`

### Implementation for User Story 4

- [X] T047 [P] [US4] Implement `scripts/bash/assess-review.sh`: consolidate `definition.md` (+ `diagrams/index.json` if present) into `elements.md` with a `source` reference per element (FR-011, SC-004), surface an `unresolved_open_questions` warning (FR-012), block with `no_definition` if no definition exists, block with `not_initialized`/`provider_not_selected` per FR-015, append `log.jsonl` entry
- [X] T048 [P] [US4] Implement `scripts/powershell/Assess-Review.ps1` with the same behavior as T047 (including FR-015 blocked cases)
- [X] T049 [P] [US4] Implement `scripts/python/assess_review.py` with the same behavior as T047 (including FR-015 blocked cases)
- [X] T050 [US4] Author `elements.md` artifact template in `templates/assess-directory/templates/elements.md` per [data-model.md](./data-model.md) §Element
- [X] T051 [US4] Author `assess-review` skill orchestration content in `templates/provider-mappings/claude-code/assess-review/SKILL.md`
- [X] T051a [P] [US4] Add LLM-output validation step to `assess-review` SKILL.md content per [contracts/skill-output-schemas.md](./contracts/skill-output-schemas.md) §assess-review (constitution Principle II)

**Checkpoint**: User Story 4 fully functional and independently testable — elements.md can be produced from US2 (+ optionally US3) content

---

## Phase 7: User Story 5 - Map Elements to STRIDE (Priority: P5)

**Goal**: An assessor can generate a STRIDE table from `elements.md`.

**Independent Test**: Run STRIDE mapping against an existing `elements.md`
and verify the table's rows each carry a STRIDE category, element, and
potential risk; verify running it before `elements.md` exists is blocked
([quickstart.md](./quickstart.md) step 6).

### Tests for User Story 5

- [X] T052 [P] [US5] Contract test for `assess-stride` (all 3 runtimes, parity, blocked-without-elements, blocked when not initialized/no provider selected per FR-015; assert every row's `element_id` resolves to a real `elements.md` entry per SC-004) in `tests/contract/test_assess_stride.py`
- [X] T053 [P] [US5] Integration test for the STRIDE mapping + blocked-without-elements flow in `tests/integration/test_stride_flow.py`

### Implementation for User Story 5

- [X] T054 [P] [US5] Implement `scripts/bash/assess-stride.sh`: map each `elements.md` entry to one or more STRIDE category rows in `stride-table.md` (FR-013), block with `elements_missing` if `elements.md` does not exist (FR-014), block with `not_initialized`/`provider_not_selected` per FR-015, append `log.jsonl` entry
- [X] T055 [P] [US5] Implement `scripts/powershell/Assess-Stride.ps1` with the same behavior as T054 (including FR-015 blocked cases)
- [X] T056 [P] [US5] Implement `scripts/python/assess_stride.py` with the same behavior as T054 (including FR-015 blocked cases)
- [X] T057 [US5] Author `stride-table.md` artifact template in `templates/assess-directory/templates/stride-table.md` per [data-model.md](./data-model.md) §STRIDE Finding
- [X] T058 [US5] Author `assess-stride` skill orchestration content in `templates/provider-mappings/claude-code/assess-stride/SKILL.md`
- [X] T058a [P] [US5] Add LLM-output validation step to `assess-stride` SKILL.md content per [contracts/skill-output-schemas.md](./contracts/skill-output-schemas.md) §assess-stride (constitution Principle II)

**Checkpoint**: All five user stories independently functional — full workflow demoable end-to-end via [quickstart.md](./quickstart.md)

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verify guarantees that span every story (parity, security,
auditability) rather than any single one

- [X] T059 [P] Run the full cross-runtime parity audit (`tests/contract/`) across all six commands and record any drift found in a new `specs/001-assess-cli-workflow/parity-audit.md`
- [X] T060 [P] Execute [quickstart.md](./quickstart.md) end-to-end once per runtime (Bash, PowerShell, Python) per its step 8
- [X] T061 [P] Author repository `README.md` documenting the init → provider-select → constitution → define → diagram → review → stride flow
- [X] T062 Security hardening pass: verify no script (T006–T058) writes outside `.assess/`/`.claude/` and no secret/credential value is ever written to `log.jsonl` (constitution Principle I)
- [X] T063 Audit-log completeness pass: verify every command, across all three runtimes and all three outcomes (`success`/`blocked`/`error`), appends exactly one `log.jsonl` entry (constitution Principle IV)
- [X] T064 [P] Integration test in `tests/integration/test_provider_switch_preserves_content.py`: build a full assessment (definition, diagram, elements.md, stride-table.md via US2–US5), re-run `assess-provider-select`, and assert all prior artifacts are byte-identical afterward (SC-005)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational only
- **User Story 2 (Phase 4)**: Depends on Foundational **and** User Story 1 (a provider must be selected before any assessment content command runs — FR-015)
- **User Story 3 (Phase 5)**: Depends on Foundational and User Story 1; independent of User Story 2 (a diagram can be submitted before or without a definition existing, per spec Assumptions)
- **User Story 4 (Phase 6)**: Depends on User Story 2 (a definition must exist — FR-011); User Story 3 content is included if present but not required
- **User Story 5 (Phase 7)**: Depends on User Story 4 (`elements.md` must exist — FR-014)
- **Polish (Phase 8)**: Depends on all five user stories being complete

Unlike a typical independent-stories feature, this pipeline has real
sequencing constraints baked into the functional requirements themselves
(FR-011, FR-014, FR-015) — stories 2→4→5 form a hard chain, while Story 3 is
the only branch that can happen in parallel with Story 2.

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Bash/PowerShell/Python implementations of the same script are parallelizable ([P]) since they are different files with no dependencies on each other
- Templates and skill-content authoring tasks depend on their story's script tasks being defined (same contract) but can be written in parallel with them
- Story complete before moving to the next in the dependency chain above

### Parallel Opportunities

- All Setup tasks marked [P] (T002–T005) can run in parallel
- All Foundational [P] tasks (T006–T011, T013–T015, T017) can run in parallel; T012 depends on nothing but is easiest done after T006–T008 exist
- Within any story, all three runtime implementations of a script are [P] against each other
- User Story 3 can proceed in parallel with User Story 2 once User Story 1 is done (both only depend on US1, not on each other)

---

## Parallel Example: User Story 1

```bash
# Launch all three runtime implementations of assess-init together:
Task: "Implement scripts/bash/assess-init.sh"
Task: "Implement scripts/powershell/Assess-Init.ps1"
Task: "Implement scripts/python/assess_init.py"

# Launch all three runtime implementations of assess-provider-select together:
Task: "Implement scripts/bash/assess-provider-select.sh"
Task: "Implement scripts/powershell/Assess-ProviderSelect.ps1"
Task: "Implement scripts/python/assess_provider_select.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (includes `/assess.constitution` — CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run [quickstart.md](./quickstart.md) steps 1–2 across all three runtimes
5. Demo the scaffolded `.assess/` + `.claude/` output

### Incremental Delivery

1. Complete Setup + Foundational → constitution command and shared helpers ready
2. Add User Story 1 → validate → demo (MVP: init + provider select)
3. Add User Story 2 → validate → demo (definitions with flagged questions)
4. Add User Story 3 → validate → demo (diagram ingestion) — can run in parallel with Story 2 work
5. Add User Story 4 → validate → demo (consolidated elements.md) — requires Story 2 done
6. Add User Story 5 → validate → demo (STRIDE table) — requires Story 4 done

### Parallel Team Strategy

With multiple developers, after Foundational is done:
- Developer A: User Story 1, then User Story 4 once Story 2 lands
- Developer B: User Story 2 (blocks Story 4/5)
- Developer C: User Story 3 (parallel with B, no downstream blockers)
- Story 5 starts once Story 4 is complete

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability; Foundational tasks (including `/assess.constitution`) intentionally have none
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate a story independently
- Every script task must conform to the JSON stdout / exit-code contract in [contracts/cli-commands.md](./contracts/cli-commands.md) — this is what makes the contract tests meaningful
