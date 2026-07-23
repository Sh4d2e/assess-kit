# CLI Command Contracts: Assess Kit

These contracts apply identically across all three script runtimes (Bash,
PowerShell, Python). A skill in `.claude/skills/assess-*/SKILL.md` invokes
the runtime-appropriate script and MUST treat the contract below — not any
runtime-specific quirk — as the source of truth. Exit codes and JSON output
shape are the parity surface exercised by the contract test suite
(`tests/contract/`).

## Conventions

- Every command emits **one JSON object to stdout** on completion (success or
  handled failure), so a calling skill can parse it regardless of runtime.
  Human-readable progress/errors go to stderr.
- Exit codes:
  - `0` — success
  - `2` — blocked by a precondition (e.g. not initialized, provider not
    selected, `elements.md` missing) — this is an expected, handled state,
    not a crash
  - `1` — unexpected error (I/O failure, invalid arguments)
- All commands accept `--project-root <path>` (defaults to current working
  directory) and never touch paths outside `<project-root>/.assess/` or
  `<project-root>/.claude/` (constitution Principle I).
- Every command that mutates state appends one entry to
  `.assess/memory/log.jsonl` before returning (constitution Principle IV),
  including on `result: "blocked"` or `result: "error"`.

## `assess-init`

**Purpose**: Scaffold `.assess/` (FR-001).

**Args**: `--project-root <path>`

**stdout (success)**:
```json
{"result": "success", "assess_dir": ".assess", "created": ["integrations", "memory", "scripts", "templates", "workflows"]}
```

**stdout (already initialized)** — exit code `2`:
```json
{"result": "blocked", "reason": "already_initialized", "assess_dir": ".assess"}
```

## `assess-provider-select`

**Purpose**: Record the chosen LLM provider and create its skill-mapping
directory (FR-003, FR-004, FR-006).

**Args**: `--project-root <path> --provider <provider_id>`

**stdout (success)**:
```json
{"result": "success", "provider_id": "claude-code", "skill_mapping_path": ".claude"}
```

**stdout (unsupported provider)** — exit code `2`:
```json
{"result": "blocked", "reason": "unsupported_provider", "supported_providers": ["claude-code"]}
```

**stdout (not initialized)** — exit code `2`:
```json
{"result": "blocked", "reason": "not_initialized"}
```

## `assess-define`

**Purpose**: Persist a system definition and its flagged open questions
(FR-008, FR-009).

**Args**: `--project-root <path> --description <text|@file> [--framework <name> ...] [--answer <question_id>=<text> ...]`

**stdout (success)**:
```json
{"result": "success", "definition_path": ".assess/assessment/definition.md", "open_questions": [{"id": "OQ-1", "status": "open", "question": "..."}]}
```

**stdout (not initialized / no provider selected)** — exit code `2`:
```json
{"result": "blocked", "reason": "not_initialized"}
```
```json
{"result": "blocked", "reason": "provider_not_selected"}
```

## `assess-diagram`

**Purpose**: Store and associate a diagram with the current assessment
(FR-010).

**Args**: `--project-root <path> --file <path> [--type network|dataflow|architecture|other]`

**stdout (accepted)**:
```json
{"result": "success", "diagram_id": "D-1", "status": "accepted", "stored_path": ".assess/assessment/diagrams/D-1.mmd"}
```

**stdout (failed to parse/store this diagram, others unaffected)**:
```json
{"result": "success", "diagram_id": "D-2", "status": "failed", "failure_reason": "unsupported file format"}
```
(Per spec Edge Cases: a per-diagram failure is still a `"success"` command
result — the command itself ran correctly and reported the failure; only
truly unexpected errors use exit code `1`.)

**stdout (not initialized / no provider selected)** — exit code `2`:
```json
{"result": "blocked", "reason": "not_initialized"}
```
```json
{"result": "blocked", "reason": "provider_not_selected"}
```

## `assess-review`

**Purpose**: Consolidate Definition + Diagrams into `elements.md` (FR-011,
FR-012).

**Args**: `--project-root <path>`

**stdout (success, no open questions)**:
```json
{"result": "success", "elements_path": ".assess/assessment/elements.md", "element_count": 12, "warnings": []}
```

**stdout (success, with warning)**:
```json
{"result": "success", "elements_path": ".assess/assessment/elements.md", "element_count": 12, "warnings": [{"type": "unresolved_open_questions", "count": 2}]}
```

**stdout (blocked — no definition yet)** — exit code `2`:
```json
{"result": "blocked", "reason": "no_definition"}
```

**stdout (not initialized / no provider selected)** — exit code `2`:
```json
{"result": "blocked", "reason": "not_initialized"}
```
```json
{"result": "blocked", "reason": "provider_not_selected"}
```

## `assess-stride`

**Purpose**: Map `elements.md` rows to STRIDE categories (FR-013, FR-014).

**Args**: `--project-root <path>`

**stdout (success)**:
```json
{"result": "success", "stride_table_path": ".assess/assessment/stride-table.md", "finding_count": 27}
```

**stdout (blocked — elements.md missing)** — exit code `2`:
```json
{"result": "blocked", "reason": "elements_missing", "hint": "run assess-review first"}
```

**stdout (not initialized / no provider selected)** — exit code `2`:
```json
{"result": "blocked", "reason": "not_initialized"}
```
```json
{"result": "blocked", "reason": "provider_not_selected"}
```

## Parity requirement

For a given command, given the same `--project-root` state and the same
arguments, the Bash, PowerShell, and Python implementations MUST produce:
1. The same exit code.
2. The same `result`/`reason` fields in the stdout JSON (field values equal;
   incidental fields like timestamps may differ).
3. The same resulting artifact content under `.assess/` (byte-equivalent
   Markdown/JSON, modulo timestamps).

This is verified by `tests/contract/`, which runs each scenario once per
runtime against a fixture project.
